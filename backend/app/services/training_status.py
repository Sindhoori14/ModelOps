"""Valid experiment training job status transitions."""

ALLOWED_STATUS_TRANSITIONS = {
    "pending": {"running", "failed"},
    "running": {"completed", "failed"},
    "completed": set(),
    "failed": {"running"},
}


def can_transition(current: str, target: str) -> bool:
    return target in ALLOWED_STATUS_TRANSITIONS.get(current, set())
