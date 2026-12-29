"""Health and readiness endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    """Liveness probe returning basic service status."""
    return {
        "status": "ok",
        "service": "modelops-backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ready")
def readiness_check() -> dict[str, str]:
    """Readiness probe confirming the API is ready to accept traffic."""
    return {
        "status": "ready",
        "service": "modelops-backend",
    }
