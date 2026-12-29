"""Data exploration and preprocessing pipeline configuration endpoints."""

import pandas as pd
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user, require_roles
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models import Dataset, DatasetVersion, PreprocessingPipeline, User
from app.services.eda import (
    compute_categorical_distributions,
    compute_correlation_matrix,
    compute_duplicate_analysis,
    compute_numeric_distributions,
    compute_outliers_iqr,
    compute_type_breakdown,
)
from app.services.storage import storage_backend

router = APIRouter(prefix="/exploration", tags=["exploration"])


def _load_df_for_dataset(db: Session, dataset_id: str, org_id: str, version_id: str | None = None) -> tuple[DatasetVersion, pd.DataFrame]:
    ds = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.organization_id == org_id).first()
    if not ds:
        raise NotFoundError("Dataset", dataset_id)
    q = db.query(DatasetVersion).filter(DatasetVersion.dataset_id == ds.id)
    version = q.filter(DatasetVersion.id == version_id).first() if version_id else q.order_by(DatasetVersion.version_number.desc()).first()
    if not version:
        raise NotFoundError("DatasetVersion", version_id or dataset_id)
    return version, pd.read_csv(storage_backend.read_path(version.storage_path))


@router.get("/{dataset_id}/types")
def column_types(dataset_id: str, version_id: str | None = None, org_id: str = Depends(get_current_org_id), db: Session = Depends(get_db)) -> dict:
    ver, df = _load_df_for_dataset(db, dataset_id, org_id, version_id)
    return {"dataset_id": dataset_id, "version_id": ver.id, "columns": compute_type_breakdown(df)}


@router.get("/{dataset_id}/duplicates")
def duplicates(dataset_id: str, version_id: str | None = None, org_id: str = Depends(get_current_org_id), db: Session = Depends(get_db)) -> dict:
    ver, df = _load_df_for_dataset(db, dataset_id, org_id, version_id)
    return {"dataset_id": dataset_id, "version_id": ver.id, **compute_duplicate_analysis(df)}


@router.get("/{dataset_id}/distributions/numeric")
def numeric_distributions(
    dataset_id: str,
    bins: int = Query(default=10, ge=2, le=50),
    version_id: str | None = None,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ver, df = _load_df_for_dataset(db, dataset_id, org_id, version_id)
    return {"dataset_id": dataset_id, "version_id": ver.id, "distributions": compute_numeric_distributions(df, bins)}


@router.get("/{dataset_id}/distributions/categorical")
def categorical_distributions(
    dataset_id: str,
    top_n: int = Query(default=10, ge=1, le=50),
    version_id: str | None = None,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ver, df = _load_df_for_dataset(db, dataset_id, org_id, version_id)
    return {"dataset_id": dataset_id, "version_id": ver.id, "distributions": compute_categorical_distributions(df, top_n)}


@router.get("/{dataset_id}/correlation")
def correlation(dataset_id: str, version_id: str | None = None, org_id: str = Depends(get_current_org_id), db: Session = Depends(get_db)) -> dict:
    ver, df = _load_df_for_dataset(db, dataset_id, org_id, version_id)
    return {"dataset_id": dataset_id, "version_id": ver.id, **compute_correlation_matrix(df)}


@router.get("/{dataset_id}/outliers")
def outliers(dataset_id: str, version_id: str | None = None, org_id: str = Depends(get_current_org_id), db: Session = Depends(get_db)) -> dict:
    ver, df = _load_df_for_dataset(db, dataset_id, org_id, version_id)
    return {"dataset_id": dataset_id, "version_id": ver.id, "outliers": compute_outliers_iqr(df)}


class PipelineCreateRequest(BaseModel):
    dataset_version_id: str
    name: str = Field(min_length=2, max_length=255)
    description: str | None = None
    numeric_imputation: str = Field(default="median", pattern="^(mean|median|most_frequent)$")
    categorical_imputation: str = Field(default="most_frequent", pattern="^(most_frequent|constant)$")
    scaling: str = Field(default="standard", pattern="^(standard|minmax|none)$")
    encoding: str = Field(default="onehot", pattern="^(onehot|none)$")
    drop_duplicates: bool = True


@router.post("/pipelines", status_code=status.HTTP_201_CREATED)
def create_preprocessing_pipeline(
    payload: PipelineCreateRequest,
    current_user: User = Depends(require_roles("admin", "ml_engineer", "data_scientist")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ver = (
        db.query(DatasetVersion)
        .join(Dataset, Dataset.id == DatasetVersion.dataset_id)
        .filter(DatasetVersion.id == payload.dataset_version_id, Dataset.organization_id == org_id)
        .first()
    )
    if not ver:
        raise NotFoundError("DatasetVersion", payload.dataset_version_id)

    cfg = payload.model_dump(exclude={"dataset_version_id", "name", "description"})
    pipe = PreprocessingPipeline(
        organization_id=org_id,
        dataset_version_id=ver.id,
        name=payload.name.strip(),
        description=payload.description,
        config=cfg,
        created_by_id=current_user.id,
    )
    db.add(pipe)
    db.commit()
    db.refresh(pipe)
    return {"id": pipe.id, "name": pipe.name, "dataset_version_id": pipe.dataset_version_id, "config": pipe.config}


@router.get("/pipelines")
def list_preprocessing_pipelines(
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    pipes = db.query(PreprocessingPipeline).filter(PreprocessingPipeline.organization_id == org_id).all()
    return [
        {"id": p.id, "name": p.name, "dataset_version_id": p.dataset_version_id, "config": p.config}
        for p in pipes
    ]
