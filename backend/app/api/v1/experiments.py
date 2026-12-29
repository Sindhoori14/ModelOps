"""Training execution, experiment tracking, evaluation, and comparison endpoints."""

import pandas as pd
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user, require_roles
from app.core.errors import ModelOpsError, NotFoundError
from app.db.session import get_db
from app.models import (
    Dataset,
    DatasetVersion,
    Experiment,
    ExperimentMetric,
    ExperimentParameter,
    ModelArtifact,
    PreprocessingPipeline,
    User,
)
from app.services.storage import storage_backend
from app.services.training import CLASSIFICATION_ALGORITHMS, REGRESSION_ALGORITHMS, train_and_evaluate

router = APIRouter(prefix="/experiments", tags=["experiments"])


class TrainingRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: str | None = None
    dataset_id: str
    dataset_version_id: str | None = None
    preprocessing_pipeline_id: str | None = None
    task_type: str = Field(pattern="^(classification|regression)$")
    algorithm: str
    target_column: str
    feature_columns: list[str] = Field(min_length=1)
    hyperparameters: dict = Field(default_factory=dict)
    test_size: float = Field(default=0.2, gt=0.05, lt=0.6)
    random_seed: int = Field(default=42, ge=0, le=1_000_000)
    cv_folds: int = Field(default=0, ge=0, le=10)


def _serialize_experiment(exp: Experiment) -> dict:
    return {
        "id": exp.id,
        "name": exp.name,
        "description": exp.description,
        "dataset_id": exp.dataset_id,
        "dataset_version_id": exp.dataset_version_id,
        "task_type": exp.task_type,
        "algorithm": exp.algorithm,
        "target_column": exp.target_column,
        "feature_columns": exp.feature_columns,
        "status": exp.status,
        "duration_seconds": exp.duration_seconds,
        "logs": exp.logs,
        "error_message": exp.error_message,
        "parameters": {p.key: p.value for p in exp.parameters},
        "metrics": {m.key: m.value for m in exp.metrics},
        "evaluation": exp.evaluation_details,
        "artifacts": [
            {
                "id": a.id,
                "name": a.name,
                "artifact_type": a.artifact_type,
                "checksum_sha256": a.checksum_sha256,
                "file_size_bytes": a.file_size_bytes,
                "trusted_internal": a.trusted_internal,
            }
            for a in exp.artifacts
        ],
        "is_archived": exp.is_archived,
        "created_at": exp.created_at.isoformat(),
    }


@router.get("/algorithms")
def list_algorithms() -> dict:
    return {
        "classification": sorted(CLASSIFICATION_ALGORITHMS.keys()),
        "regression": sorted(REGRESSION_ALGORITHMS.keys()),
    }


@router.post("/train", status_code=status.HTTP_201_CREATED)
def train_experiment(
    payload: TrainingRequest,
    current_user: User = Depends(require_roles("admin", "ml_engineer", "data_scientist")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ds = db.query(Dataset).filter(Dataset.id == payload.dataset_id, Dataset.organization_id == org_id).first()
    if not ds:
        raise NotFoundError("Dataset", payload.dataset_id)

    ver_q = db.query(DatasetVersion).filter(DatasetVersion.dataset_id == ds.id)
    version = (
        ver_q.filter(DatasetVersion.id == payload.dataset_version_id).first()
        if payload.dataset_version_id
        else ver_q.order_by(DatasetVersion.version_number.desc()).first()
    )
    if not version:
        raise NotFoundError("DatasetVersion", payload.dataset_version_id or ds.id)

    prep_cfg = {}
    if payload.preprocessing_pipeline_id:
        pipe = (
            db.query(PreprocessingPipeline)
            .filter(
                PreprocessingPipeline.id == payload.preprocessing_pipeline_id,
                PreprocessingPipeline.organization_id == org_id,
            )
            .first()
        )
        if not pipe:
            raise NotFoundError("PreprocessingPipeline", payload.preprocessing_pipeline_id)
        prep_cfg = pipe.config

    exp = Experiment(
        organization_id=org_id,
        workspace_id=ds.workspace_id,
        dataset_id=ds.id,
        dataset_version_id=version.id,
        preprocessing_pipeline_id=payload.preprocessing_pipeline_id,
        name=payload.name.strip(),
        description=payload.description,
        task_type=payload.task_type,
        algorithm=payload.algorithm,
        target_column=payload.target_column,
        feature_columns=payload.feature_columns,
        status="running",
        created_by_id=current_user.id,
    )
    db.add(exp)
    db.flush()

    base_params = {
        "test_size": str(payload.test_size),
        "random_seed": str(payload.random_seed),
        "cv_folds": str(payload.cv_folds),
    }
    for k, v in {**base_params, **{f"hp.{hk}": str(hv) for hk, hv in payload.hyperparameters.items()}}.items():
        db.add(ExperimentParameter(experiment_id=exp.id, key=k, value=v))
    db.commit()

    try:
        df = pd.read_csv(storage_backend.read_path(version.storage_path))
        result = train_and_evaluate(
            df=df,
            org_id=org_id,
            experiment_id=exp.id,
            task_type=payload.task_type,
            algorithm=payload.algorithm,
            target_column=payload.target_column,
            feature_columns=payload.feature_columns,
            hyperparameters=payload.hyperparameters,
            test_size=payload.test_size,
            random_seed=payload.random_seed,
            cv_folds=payload.cv_folds,
            preprocessing_cfg=prep_cfg,
        )
        exp.status = "completed"
        exp.duration_seconds = result["duration_seconds"]
        exp.logs = result["logs"]
        exp.evaluation_details = result["evaluation"]
        for mk, mv in result["metrics"].items():
            db.add(ExperimentMetric(experiment_id=exp.id, key=mk, value=float(mv)))
        art = result["artifact"]
        db.add(
            ModelArtifact(
                organization_id=org_id,
                experiment_id=exp.id,
                name=f"{exp.name}-artifact",
                storage_path=art["storage_path"],
                checksum_sha256=art["checksum_sha256"],
                file_size_bytes=art["file_size_bytes"],
                trusted_internal=True,
                schema_metadata=art["schema_metadata"],
            )
        )
        db.commit()
        db.refresh(exp)
        return _serialize_experiment(exp)
    except ModelOpsError as exc:
        exp.status = "failed"
        exp.error_message = exc.message
        db.commit()
        raise
    except Exception as exc:
        exp.status = "failed"
        exp.error_message = str(exc)
        db.commit()
        raise ModelOpsError(f"Training failed: {exc}", code="TRAINING_FAILED", status_code=400) from exc


@router.get("")
def list_experiments(
    task_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    archived: bool = Query(default=False),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    q = db.query(Experiment).filter(Experiment.organization_id == org_id, Experiment.is_archived.is_(archived))
    if task_type:
        q = q.filter(Experiment.task_type == task_type)
    if status_filter:
        q = q.filter(Experiment.status == status_filter)
    return [_serialize_experiment(e) for e in q.order_by(Experiment.created_at.desc()).all()]


@router.get("/compare")
def compare_experiments(
    ids: str = Query(..., description="Comma-separated experiment IDs"),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    id_list = [i.strip() for i in ids.split(",") if i.strip()]
    exps = (
        db.query(Experiment)
        .filter(Experiment.organization_id == org_id, Experiment.id.in_(id_list))
        .all()
    )
    return {"experiments": [_serialize_experiment(e) for e in exps]}


@router.get("/{experiment_id}")
def get_experiment(
    experiment_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    exp = db.query(Experiment).filter(Experiment.id == experiment_id, Experiment.organization_id == org_id).first()
    if not exp:
        raise NotFoundError("Experiment", experiment_id)
    return _serialize_experiment(exp)


@router.post("/{experiment_id}/archive")
def archive_experiment(
    experiment_id: str,
    current_user: User = Depends(require_roles("admin", "ml_engineer", "data_scientist")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    _ = current_user
    exp = db.query(Experiment).filter(Experiment.id == experiment_id, Experiment.organization_id == org_id).first()
    if not exp:
        raise NotFoundError("Experiment", experiment_id)
    exp.is_archived = True
    db.commit()
    return {"id": exp.id, "is_archived": True}
