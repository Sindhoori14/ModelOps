"""Upload filename sanitization and safety checks."""

import re

ALLOWED_DATASET_EXTENSIONS = (".csv", ".parquet", ".json")


def sanitize_upload_filename(filename: str) -> str:
    base = filename.replace("\\", "/").split("/")[-1]
    base = re.sub(r"[\x00-\x1f\x7f]+", "", base)
    return base.strip() or "dataset.csv"


def is_allowed_upload(
    filename: str,
    allowed_extensions: tuple[str, ...] = ALLOWED_DATASET_EXTENSIONS,
) -> bool:
    """Return True if the sanitized filename has an allowed extension."""
    cleaned = sanitize_upload_filename(filename).lower()
    return any(cleaned.endswith(ext) for ext in allowed_extensions)
