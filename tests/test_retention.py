"""Tests for data retention helpers."""

from datetime import datetime, timedelta, timezone

from app.services.retention import is_expired


def test_is_expired():
    old = datetime.now(timezone.utc) - timedelta(days=10)
    recent = datetime.now(timezone.utc) - timedelta(days=1)
    assert is_expired(old, days=5) is True
    assert is_expired(recent, days=5) is False
