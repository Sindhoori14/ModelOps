"""Data retention window calculation utilities."""

from datetime import datetime, timedelta, timezone

from app.core.config import settings


def retention_cutoff(days: int | None = None) -> datetime:
    window = settings.DEFAULT_RETENTION_DAYS if days is None else max(1, days)
    return datetime.now(timezone.utc) - timedelta(days=window)


def is_expired(created_at: datetime, days: int | None = None) -> bool:
    """Return True if created_at is older than the retention cutoff."""
    ts = created_at if created_at.tzinfo is not None else created_at.replace(tzinfo=timezone.utc)
    return ts < retention_cutoff(days)
