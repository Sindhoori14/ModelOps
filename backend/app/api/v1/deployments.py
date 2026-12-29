"""Model deployment management and real-time prediction API endpoints."""

import re
import time
import uuid

import pandas as pd
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user, require_roles
from app.core.errors import ModelOpsError, NotFoundError
from app.db.session import get_db
from app.models import Deployment, ModelArtifact, ModelVersion, PredictionLog, RegisteredModel, User
from app.services.model_loader import load_verified_pipeline

router = APIRouter(prefix="/deployments", tags=["deployments"])


def _slugify(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:60] or "model"
    return f"{base}-{uuid.uuid4().hex[:6]}"


class CreateDeploymentRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    registered_model_id: str
    model_version_id: str
    description: str | None = None


class PredictRequest(BaseModel):
    features: dict


def _serialize_deployment(d: Deployment) -> dict:
    return {
        "id": d.id,
        "name": d.name,
        "slug": d.slug,
        "registered_model_id": d.registered_model_id,
        "model_version_id": d.model_version_id,
        "status": d.status,
        "endpoint_path": d.endpoint_path,
        "description": d.description,
        "created_at": d.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_deployment(
    payload: CreateDeploymentRequest,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    model = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.id == payload.registered_model_id, RegisteredModel.organization_id == org_id)
        .first()
    )
    if not model:
        raise NotFoundError("RegisteredModel", payload.registered_model_id)
    version = (
        db.query(ModelVersion)
        .filter(ModelVersion.id == payload.model_version_id, ModelVersion.registered_model_id == model.id)
        .first()
    )
    if not version:
        raise NotFoundError("ModelVersion", payload.model_version_id)

    slug = _slugify(payload.name)
    dep = Deployment(
        organization_id=org_id,
        registered_model_id=model.id,
        model_version_id=version.id,
        name=payload.name.strip(),
        slug=slug,
        status="active",
        endpoint_path=f"/api/v1/deployments/{slug}/predict",
        description=payload.description,
        created_by_id=current_user.id,
    )
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return _serialize_deployment(dep)


@router.get("")
def list_deployments(
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    deps = db.query(Deployment).filter(Deployment.organization_id == org_id).order_by(Deployment.created_at.desc()).all()
    return [_serialize_deployment(d) for d in deps]


@router.get("/{deployment_id}/health")
def deployment_health(
    deployment_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    dep = db.query(Deployment).filter(Deployment.id == deployment_id, Deployment.organization_id == org_id).first()
    if not dep:
        raise NotFoundError("Deployment", deployment_id)
    return {"id": dep.id, "slug": dep.slug, "status": dep.status, "healthy": dep.status == "active"}


@router.post("/{deployment_id}/predict")
def predict(
    deployment_id: str,
    payload: PredictRequest,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    dep = (
        db.query(Deployment)
        .filter(
            (Deployment.id == deployment_id) | (Deployment.slug == deployment_id),
            Deployment.organization_id == org_id,
        )
        .first()
    )
    if not dep or dep.status != "active":
        raise NotFoundError("Active Deployment", deployment_id)

    mv = db.query(ModelVersion).filter(ModelVersion.id == dep.model_version_id).first()
    artifact = db.query(ModelArtifact).filter(ModelArtifact.id == mv.artifact_id).first()
    if not mv or not artifact or not artifact.trusted_internal:
        raise ModelOpsError("Model artifact unavailable or untrusted", code="INVALID_ARTIFACT", status_code=500)

    expected_cols = (artifact.schema_metadata or {}).get("feature_columns", [])
    missing = [c for c in expected_cols if c not in payload.features]
    if missing:
        raise ModelOpsError(
            f"Missing required input features: {missing}",
            code="INVALID_INPUT_SCHEMA",
            status_code=422,
        )

    start = time.perf_counter()
    try:
        pipeline = load_verified_pipeline(artifact.storage_path, artifact.checksum_sha256)
        row_df = pd.DataFrame([{c: payload.features[c] for c in expected_cols}])
        pred = pipeline.predict(row_df)[0]
        output: dict = {"prediction": pred.item() if hasattr(pred, "item") else pred}
        if hasattr(pipeline, "predict_proba"):
            probs = pipeline.predict_proba(row_df)[0]
            output["probabilities"] = [round(float(p), 6) for p in probs.tolist()]
        latency_ms = round((time.perf_counter() - start) * 1000, 3)

        db.add(
            PredictionLog(
                organization_id=org_id,
                deployment_id=dep.id,
                model_version_id=mv.id,
                input_payload=payload.features,
                prediction_output=output,
                latency_ms=latency_ms,
                is_error=False,
            )
        )
        db.commit()
        return {
            "deployment_id": dep.id,
            "model_version_id": mv.id,
            "latency_ms": latency_ms,
            **output,
        }
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 3)
        db.add(
            PredictionLog(
                organization_id=org_id,
                deployment_id=dep.id,
                model_version_id=mv.id,
                input_payload=payload.features,
                prediction_output={},
                latency_ms=latency_ms,
                is_error=True,
                error_message=str(exc),
            )
        )
        db.commit()
        raise ModelOpsError(f"Prediction failed: {exc}", code="PREDICTION_FAILED", status_code=400) from exc


@router.delete("/{deployment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_deployment(
    deployment_id: str,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> None:
    _ = current_user
    dep = db.query(Deployment).filter(Deployment.id == deployment_id, Deployment.organization_id == org_id).first()
    if not dep:
        raise NotFoundError("Deployment", deployment_id)
    db.delete(dep)
    db.commit()
