"""CSV validation, safe parsing, and schema/metadata extraction helpers."""

import io
from typing import Any

import numpy as np
import pandas as pd

from app.core.config import settings
from app.core.errors import ModelOpsError

ALLOWED_EXTENSIONS = {".csv"}


def validate_csv_upload(filename: str, content: bytes) -> dict[str, Any]:
    """Validate uploaded CSV filename, size limit, encoding, and tabular structure."""
    if not filename or not any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise ModelOpsError(
            "Only CSV files (.csv) are permitted",
            code="INVALID_FILE_TYPE",
            status_code=400,
        )
    if len(content) == 0:
        raise ModelOpsError("Uploaded file is empty", code="EMPTY_FILE", status_code=400)
    if len(content) > settings.max_upload_size_bytes:
        raise ModelOpsError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB",
            code="FILE_TOO_LARGE",
            status_code=413,
        )
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise ModelOpsError(
            f"Failed to parse CSV content: {exc}",
            code="INVALID_CSV",
            status_code=400,
        ) from exc

    if df.empty or len(df.columns) == 0:
        raise ModelOpsError("CSV must contain at least one row and one column", code="EMPTY_CSV", status_code=400)

    if any(str(col).strip() == "" for col in df.columns):
        raise ModelOpsError("CSV contains empty column header names", code="INVALID_HEADERS", status_code=400)

    issues: list[str] = []
    if df.duplicated().sum() > 0:
        issues.append(f"Contains {int(df.duplicated().sum())} duplicate rows")
    if df.isna().sum().sum() > 0:
        issues.append(f"Contains {int(df.isna().sum().sum())} missing cells")

    return {
        "status": "valid" if not issues else "valid_with_warnings",
        "warnings": issues,
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
    }


def infer_column_type(series: pd.Series) -> str:
    """Infer semantic column type from a pandas Series."""
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "integer" if pd.api.types.is_integer_dtype(series) else "float"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if series.nunique(dropna=True) <= 20:
        return "categorical"
    return "text"


def _clean_scalar(val: Any) -> Any:
    if val is None or (isinstance(val, float) and (np.isnan(val) or np.isinf(val))):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return round(float(val), 6)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    return val


def extract_dataset_metadata(df: pd.DataFrame) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Extract per-column metadata and dataset-level summary statistics."""
    columns_meta: list[dict[str, Any]] = []
    total_rows = max(len(df), 1)
    summary: dict[str, Any] = {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "duplicate_count": int(df.duplicated().sum()),
        "missing_cell_count": int(df.isna().sum().sum()),
        "numeric_columns": [],
        "categorical_columns": [],
    }

    for col in df.columns:
        series = df[col]
        inferred = infer_column_type(series)
        missing_count = int(series.isna().sum())
        col_stats: dict[str, Any] = {}
        if inferred in {"integer", "float"}:
            summary["numeric_columns"].append(str(col))
            non_null = series.dropna()
            if not non_null.empty:
                col_stats = {
                    "mean": _clean_scalar(non_null.mean()),
                    "std": _clean_scalar(non_null.std()),
                    "min": _clean_scalar(non_null.min()),
                    "q25": _clean_scalar(non_null.quantile(0.25)),
                    "median": _clean_scalar(non_null.median()),
                    "q75": _clean_scalar(non_null.quantile(0.75)),
                    "max": _clean_scalar(non_null.max()),
                }
        else:
            summary["categorical_columns"].append(str(col))
            top_vals = series.dropna().astype(str).value_counts().head(5).to_dict()
            col_stats = {"top_values": {k: int(v) for k, v in top_vals.items()}}

        columns_meta.append(
            {
                "name": str(col),
                "inferred_type": inferred,
                "raw_dtype": str(series.dtype),
                "missing_count": missing_count,
                "missing_ratio": round(missing_count / total_rows, 4),
                "unique_count": int(series.nunique(dropna=True)),
                "stats": col_stats,
            }
        )

    return columns_meta, summary


def load_dataframe_from_bytes(content: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(content))
