"""Model registry, versioning, lineage, stage transitions, and model comparison endpoints."""

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user, require_roles
from app.core.errors import ConflictError, ModelOpsError, NotFoundError
from app.db.session import get_db
from app.models import Experiment, ModelArtifact, ModelVersion, RegisteredModel, User
from app.services.model_card import build_model_card, render_model_card_markdown

router = APIRouter(prefix="/models", tags=["model-registry"])

VALID_STAGES = {"none", "staging", "production", "archived"}


class RegisterModelRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: str | None = None
    task_type: str = Field(pattern="^(classification|regression)$")


class CreateVersionRequest(BaseModel):
    experiment_id: str
    notes: str | None = None


class StageTransitionRequest(BaseModel):
    stage: str = Field(pattern="^(none|staging|production|archived)$")
    confirm_replace_production: bool = False


def _serialize_version(v: ModelVersion) -> dict:
    return {
        "id": v.id,
        "registered_model_id": v.registered_model_id,
        "version_number": v.version_number,
        "experiment_id": v.experiment_id,
        "dataset_version_id": v.dataset_version_id,
        "artifact_id": v.artifact_id,
        "stage": v.stage,
        "status": v.status,
        "notes": v.notes,
        "metrics_snapshot": v.metrics_snapshot,
        "feature_schema": v.feature_schema,
        "created_at": v.created_at.isoformat(),
    }


def _serialize_model(m: RegisteredModel) -> dict:
    versions = sorted(m.versions, key=lambda v: v.version_number, reverse=True)
    return {
        "id": m.id,
        "name": m.name,
        "description": m.description,
        "task_type": m.task_type,
        "created_at": m.created_at.isoformat(),
        "latest_version": _serialize_version(versions[0]) if versions else None,
        "version_count": len(versions),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def register_model(
    payload: RegisterModelRequest,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    existing = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.organization_id == org_id, RegisteredModel.name == payload.name.strip())
        .first()
    )
    if existing:
        raise ConflictError(f"Model '{payload.name}' already exists in this organization")
    model = RegisteredModel(
        organization_id=org_id,
        name=payload.name.strip(),
        description=payload.description,
        task_type=payload.task_type,
        created_by_id=current_user.id,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return _serialize_model(model)


@router.get("")
def list_models(
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    models = db.query(RegisteredModel).filter(RegisteredModel.organization_id == org_id).all()
    return [_serialize_model(m) for m in models]


@router.get("/compare")
def compare_models(
    version_ids: str = Query(..., description="Comma-separated model version IDs"),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ids = [i.strip() for i in version_ids.split(",") if i.strip()]
    versions = (
        db.query(ModelVersion)
        .join(RegisteredModel, RegisteredModel.id == ModelVersion.registered_model_id)
        .filter(RegisteredModel.organization_id == org_id, ModelVersion.id.in_(ids))
        .all()
    )
    return {"versions": [_serialize_version(v) for v in versions]}


@router.get("/{model_id}")
def get_model(
    model_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    m = db.query(RegisteredModel).filter(RegisteredModel.id == model_id, RegisteredModel.organization_id == org_id).first()
    if not m:
        raise NotFoundError("RegisteredModel", model_id)
    data = _serialize_model(m)
    data["versions"] = [_serialize_version(v) for v in sorted(m.versions, key=lambda v: v.version_number, reverse=True)]
    return data


@router.post("/{model_id}/versions", status_code=status.HTTP_201_CREATED)
def create_model_version(
    model_id: str,
    payload: CreateVersionRequest,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    _ = current_user
    m = db.query(RegisteredModel).filter(RegisteredModel.id == model_id, RegisteredModel.organization_id == org_id).first()
    if not m:
        raise NotFoundError("RegisteredModel", model_id)
    exp = db.query(Experiment).filter(Experiment.id == payload.experiment_id, Experiment.organization_id == org_id).first()
    if not exp or exp.status != "completed":
        raise ModelOpsError("Experiment not found or not completed", code="INVALID_EXPERIMENT", status_code=400)
    artifact = db.query(ModelArtifact).filter(ModelArtifact.experiment_id == exp.id, ModelArtifact.trusted_internal.is_(True)).first()
    if not artifact:
        raise ModelOpsError("No trusted internal artifact found for experiment", code="NO_ARTIFACT", status_code=400)

    latest = (
        db.query(ModelVersion)
        .filter(ModelVersion.registered_model_id == m.id)
        .order_by(ModelVersion.version_number.desc())
        .first()
    )
    next_num = (latest.version_number + 1) if latest else 1
    meta = artifact.schema_metadata or {}
    mv = ModelVersion(
        registered_model_id=m.id,
        version_number=next_num,
        experiment_id=exp.id,
        dataset_version_id=exp.dataset_version_id,
        artifact_id=artifact.id,
        stage="none",
        notes=payload.notes,
        metrics_snapshot={met.key: met.value for met in exp.metrics},
        feature_schema=meta.get("feature_schema", {}),
        reference_stats=meta.get("reference_stats", {}),
    )
    db.add(mv)
    db.commit()
    db.refresh(mv)
    return _serialize_version(mv)


@router.post("/{model_id}/versions/{version_id}/stage")
def transition_version_stage(
    model_id: str,
    version_id: str,
    payload: StageTransitionRequest,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    _ = current_user
    m = db.query(RegisteredModel).filter(RegisteredModel.id == model_id, RegisteredModel.organization_id == org_id).first()
    if not m:
        raise NotFoundError("RegisteredModel", model_id)
    mv = db.query(ModelVersion).filter(ModelVersion.id == version_id, ModelVersion.registered_model_id == m.id).first()
    if not mv:
        raise NotFoundError("ModelVersion", version_id)

    if payload.stage == "production":
        existing_prod = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.registered_model_id == m.id,
                ModelVersion.stage == "production",
                ModelVersion.id != mv.id,
            )
            .all()
        )
        if existing_prod and not payload.confirm_replace_production:
            raise ConflictError(
                "A production version already exists. Pass confirm_replace_production=true to promote and archive the previous version."
            )
        for old in existing_prod:
            old.stage = "archived"

    mv.stage = payload.stage
    db.commit()
    db.refresh(mv)
    return _serialize_version(mv)


@router.get("/{model_id}/versions/{version_id}/lineage")
def get_model_lineage(
    model_id: str,
    version_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    m = db.query(RegisteredModel).filter(RegisteredModel.id == model_id, RegisteredModel.organization_id == org_id).first()
    if not m:
        raise NotFoundError("RegisteredModel", model_id)
    mv = db.query(ModelVersion).filter(ModelVersion.id == version_id, ModelVersion.registered_model_id == m.id).first()
    if not mv:
        raise NotFoundError("ModelVersion", version_id)
    return {
        "model_id": m.id,
        "model_name": m.name,
        "version_id": mv.id,
        "version_number": mv.version_number,
        "experiment_id": mv.experiment_id,
        "dataset_version_id": mv.dataset_version_id,
        "artifact_id": mv.artifact_id,
        "stage": mv.stage,
    }


@router.get("/{model_id}/versions/{version_id}/model-card")
def get_model_card(
    model_id: str,
    version_id: str,
    output_format: str = Query(default="json", alias="format", pattern="^(json|markdown)$"),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
):
    """Generate a structured Model Card (JSON or Markdown) for a model version."""
    m = db.query(RegisteredModel).filter(RegisteredModel.id == model_id, RegisteredModel.organization_id == org_id).first()
    if not m:
        raise NotFoundError("RegisteredModel", model_id)
    mv = db.query(ModelVersion).filter(ModelVersion.id == version_id, ModelVersion.registered_model_id == m.id).first()
    if not mv:
        raise NotFoundError("ModelVersion", version_id)
    card = build_model_card(
        model_id=m.id,
        model_name=m.name,
        task_type=m.task_type,
        version_id=mv.id,
        version_number=mv.version_number,
        stage=mv.stage,
        status=mv.status,
        description=m.description,
        notes=mv.notes,
        experiment_id=mv.experiment_id,
        dataset_version_id=mv.dataset_version_id,
        artifact_id=mv.artifact_id,
        metrics_snapshot=mv.metrics_snapshot,
        feature_schema=mv.feature_schema,
        reference_stats=mv.reference_stats,
        created_at=mv.created_at.isoformat(),
    )
    if output_format == "markdown":
        return PlainTextResponse(render_model_card_markdown(card), media_type="text/markdown")
    return card
