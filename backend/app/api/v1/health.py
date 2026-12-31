"""Health and readiness endpoints."""

from datetime import datetime, timezone
import time

from fastapi import APIRouter

router = APIRouter()
_START_TIME = time.monotonic()


@router.get("/health")
def health_check() -> dict[str, str]:
    """Liveness probe returning basic service status."""
    return {
        "status": "ok",
        "service": "modelops-backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ready")
def readiness_check() -> dict[str, object]:
    """Readiness probe confirming the API is ready to accept traffic."""
    return {
        "status": "ready",
        "service": "modelops-backend",
        "uptime_seconds": round(time.monotonic() - _START_TIME, 3),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
