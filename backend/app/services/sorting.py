"""Allowlist helpers for safe API sorting."""

DATASET_SORT_FIELDS = {"name", "created_at", "updated_at"}
EXPERIMENT_SORT_FIELDS = {"name", "created_at", "duration_seconds", "status"}


def validate_sort_field(field: str, allowlist: set[str], default: str = "created_at") -> str:
    return field if field in allowlist else default


def normalize_sort_direction(direction: str | None, default: str = "desc") -> str:
    """Normalize sort direction to 'asc' or 'desc'."""
    if not direction:
        return default
    cleaned = direction.strip().lower()
    return cleaned if cleaned in {"asc", "desc"} else default
