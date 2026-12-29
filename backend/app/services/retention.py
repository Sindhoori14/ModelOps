"""Data retention window calculation utilities."""

from datetime import datetime, timedelta, timezone

from app.core.config import settings


def retention_cutoff(days: int | None = None) -> datetime:
    window = settings.DEFAULT_RETENTION_DAYS if days is None else max(1, days)
    return datetime.now(timezone.utc) - timedelta(days=window)
