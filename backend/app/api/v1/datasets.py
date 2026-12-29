"""Dataset management endpoints: upload, validation, metadata, preview, versioning, search, stats."""

import json
import uuid

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user, require_roles
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models import Dataset, DatasetColumn, DatasetVersion, User
from app.schemas.dataset import DatasetResponse, DatasetVersionResponse
from app.services.dataset_validation import (
    extract_dataset_metadata,
    load_dataframe_from_bytes,
    validate_csv_upload,
)
from app.services.storage import storage_backend

router = APIRouter(prefix="/datasets", tags=["datasets"])


def _get_dataset_or_404(db: Session, dataset_id: str, org_id: str) -> Dataset:
    ds = (
        db.query(Dataset)
        .filter(Dataset.id == dataset_id, Dataset.organization_id == org_id)
        .first()
    )
    if not ds:
        raise NotFoundError("Dataset", dataset_id)
    return ds


def _get_latest_version(db: Session, dataset_id: str, version_id: str | None = None) -> DatasetVersion:
    query = db.query(DatasetVersion).filter(DatasetVersion.dataset_id == dataset_id)
    if version_id:
        version = query.filter(DatasetVersion.id == version_id).first()
    else:
        version = query.order_by(DatasetVersion.version_number.desc()).first()
    if not version:
        raise NotFoundError("DatasetVersion", version_id or dataset_id)
    return version


def _persist_version(
    db: Session,
    dataset: Dataset,
    org_id: str,
    filename: str,
    content: bytes,
    version_number: int,
) -> DatasetVersion:
    report = validate_csv_upload(filename, content)
    df = load_dataframe_from_bytes(content)
    cols_meta, summary = extract_dataset_metadata(df)

    stored_name = f"{dataset.id}_v{version_number}_{uuid.uuid4().hex[:8]}.csv"
    rel_path, checksum, size_bytes = storage_backend.save_bytes("datasets", org_id, stored_name, content)

    version = DatasetVersion(
        dataset_id=dataset.id,
        version_number=version_number,
        filename=filename,
        storage_path=rel_path,
        file_size_bytes=size_bytes,
        checksum_sha256=checksum,
        row_count=summary["row_count"],
        column_count=summary["column_count"],
        duplicate_count=summary["duplicate_count"],
        missing_cell_count=summary["missing_cell_count"],
        summary_stats=summary,
        validation_status=report["status"],
        validation_report=report,
    )
    db.add(version)
    db.flush()

    for col in cols_meta:
        db.add(
            DatasetColumn(
                dataset_version_id=version.id,
                name=col["name"],
                inferred_type=col["inferred_type"],
                raw_dtype=col["raw_dtype"],
                missing_count=col["missing_count"],
                missing_ratio=col["missing_ratio"],
                unique_count=col["unique_count"],
                stats=col["stats"],
            )
        )
    db.commit()
    db.refresh(version)
    return version


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str | None = Form(default=None),
    workspace_id: str | None = Form(default=None),
    tags: str = Form(default="[]"),
    current_user: User = Depends(require_roles("admin", "ml_engineer", "data_scientist")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    content = await file.read()
    try:
        parsed_tags = json.loads(tags) if tags else []
        if not isinstance(parsed_tags, list):
            parsed_tags = []
    except json.JSONDecodeError:
        parsed_tags = [t.strip() for t in tags.split(",") if t.strip()]

    dataset = Dataset(
        organization_id=org_id,
        workspace_id=workspace_id,
        name=name.strip(),
        description=description,
        tags=[str(t) for t in parsed_tags],
        created_by_id=current_user.id,
    )
    db.add(dataset)
    db.flush()

    version = _persist_version(db, dataset, org_id, file.filename or "dataset.csv", content, 1)
    db.refresh(dataset)
    resp = DatasetResponse.model_validate(dataset)
    resp.latest_version = DatasetVersionResponse.model_validate(version)
    return resp.model_dump()


@router.get("", response_model=list[DatasetResponse])
def list_datasets(
    q: str | None = Query(default=None, description="Search by dataset name or description"),
    archived: bool = Query(default=False),
    sort_by: str = Query(default="created_at", pattern="^(name|created_at|updated_at)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(Dataset).filter(Dataset.organization_id == org_id, Dataset.is_archived.is_(archived))
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(Dataset.name.ilike(pattern) | Dataset.description.ilike(pattern))
    order_col = getattr(Dataset, sort_by)
    query = query.order_by(asc(order_col) if sort_order == "asc" else desc(order_col))
    items = query.all()

    results = []
    for ds in items:
        latest = (
            db.query(DatasetVersion)
            .filter(DatasetVersion.dataset_id == ds.id)
            .order_by(DatasetVersion.version_number.desc())
            .first()
        )
        r = DatasetResponse.model_validate(ds)
        if latest:
            r.latest_version = DatasetVersionResponse.model_validate(latest)
        results.append(r.model_dump())
    return results


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(
    dataset_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    latest = _get_latest_version(db, ds.id)
    r = DatasetResponse.model_validate(ds)
    r.latest_version = DatasetVersionResponse.model_validate(latest)
    return r.model_dump()


@router.post("/{dataset_id}/versions", response_model=DatasetVersionResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset_version(
    dataset_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("admin", "ml_engineer", "data_scientist")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> DatasetVersion:
    _ = current_user
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    latest = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.dataset_id == ds.id)
        .order_by(DatasetVersion.version_number.desc())
        .first()
    )
    next_version = (latest.version_number + 1) if latest else 1
    content = await file.read()
    return _persist_version(db, ds, org_id, file.filename or "dataset.csv", content, next_version)


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionResponse])
def list_dataset_versions(
    dataset_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[DatasetVersion]:
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    return (
        db.query(DatasetVersion)
        .filter(DatasetVersion.dataset_id == ds.id)
        .order_by(DatasetVersion.version_number.desc())
        .all()
    )


@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: str,
    version_id: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    version = _get_latest_version(db, ds.id, version_id)
    path = storage_backend.read_path(version.storage_path)
    df = pd.read_csv(path)
    sliced = df.iloc[offset : offset + limit].where(pd.notnull(df), None)
    return {
        "dataset_id": ds.id,
        "version_id": version.id,
        "version_number": version.version_number,
        "columns": [str(c) for c in df.columns],
        "total_rows": int(len(df)),
        "offset": offset,
        "limit": limit,
        "rows": sliced.to_dict(orient="records"),
    }


@router.get("/{dataset_id}/statistics")
def dataset_statistics(
    dataset_id: str,
    version_id: str | None = Query(default=None),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    version = _get_latest_version(db, ds.id, version_id)
    return {
        "dataset_id": ds.id,
        "version_id": version.id,
        "summary": version.summary_stats,
        "columns": [
            {
                "name": c.name,
                "inferred_type": c.inferred_type,
                "raw_dtype": c.raw_dtype,
                "missing_count": c.missing_count,
                "missing_ratio": c.missing_ratio,
                "unique_count": c.unique_count,
                "stats": c.stats,
            }
            for c in version.columns
        ],
    }


@router.get("/{dataset_id}/missing-values")
def dataset_missing_values(
    dataset_id: str,
    version_id: str | None = Query(default=None),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    version = _get_latest_version(db, ds.id, version_id)
    return {
        "dataset_id": ds.id,
        "version_id": version.id,
        "total_missing_cells": version.missing_cell_count,
        "columns": [
            {
                "column": c.name,
                "missing_count": c.missing_count,
                "missing_ratio": c.missing_ratio,
            }
            for c in version.columns
        ],
    }


@router.post("/{dataset_id}/archive")
def archive_dataset(
    dataset_id: str,
    current_user: User = Depends(require_roles("admin", "ml_engineer", "data_scientist")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    _ = current_user
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    ds.is_archived = True
    db.commit()
    return {"id": ds.id, "is_archived": True}


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: str,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> None:
    _ = current_user
    ds = _get_dataset_or_404(db, dataset_id, org_id)
    for v in ds.versions:
        storage_backend.delete(v.storage_path)
    db.delete(ds)
    db.commit()
