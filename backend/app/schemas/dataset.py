"""Pydantic schemas for datasets, versions, columns, and analysis responses."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DatasetColumnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    inferred_type: str
    raw_dtype: str
    missing_count: int
    missing_ratio: float
    unique_count: int
    stats: dict


class DatasetVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    dataset_id: str
    version_number: int
    filename: str
    file_size_bytes: int
    checksum_sha256: str
    row_count: int
    column_count: int
    duplicate_count: int
    missing_cell_count: int
    summary_stats: dict
    validation_status: str
    validation_report: dict
    created_at: datetime
    columns: list[DatasetColumnResponse] = []


class DatasetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    workspace_id: str | None = None
    name: str
    description: str | None = None
    tags: list[str]
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    latest_version: DatasetVersionResponse | None = None
