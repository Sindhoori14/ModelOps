"""Deployment status definitions."""

DEPLOYMENT_STATUSES = {"active", "paused", "deleted"}


def is_valid_deployment_status(status: str) -> bool:
    """Return True if status is a recognized deployment status."""
    return status in DEPLOYMENT_STATUSES


def can_serve_traffic(status: str) -> bool:
    """Return True only when a deployment is active."""
    return status == "active"
