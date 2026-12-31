"""Valid experiment training job status transitions."""

ALLOWED_STATUS_TRANSITIONS = {
    "pending": {"running", "failed"},
    "running": {"completed", "failed"},
    "completed": set(),
    "failed": {"running"},
}


def can_transition(current: str, target: str) -> bool:
    return target in ALLOWED_STATUS_TRANSITIONS.get(current, set())


def is_terminal_status(status: str) -> bool:
    """Return True if the training status is terminal (completed)."""
    return status == "completed"


def is_active_status(status: str) -> bool:
    """Return True if the training job is queued or currently running."""
    return status in {"pending", "running"}
