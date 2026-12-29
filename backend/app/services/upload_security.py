"""Upload filename sanitization and safety checks."""

import re


def sanitize_upload_filename(filename: str) -> str:
    base = filename.replace("\\", "/").split("/")[-1]
    base = re.sub(r"[\x00-\x1f\x7f]+", "", base)
    return base.strip() or "dataset.csv"
