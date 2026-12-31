"""Safe model stage transition rules."""

STAGES = ("none", "staging", "production", "archived")

ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "none": ("staging", "archived"),
    "staging": ("production", "archived", "none"),
    "production": ("archived", "staging"),
    "archived": ("staging",),
}


def is_valid_stage(stage: str) -> bool:
    return stage in STAGES


def validate_stage_transition(current_stage: str, target_stage: str) -> bool:
    """Return True if transitioning from current_stage to target_stage is allowed."""
    if not is_valid_stage(current_stage) or not is_valid_stage(target_stage):
        return False
    if current_stage == target_stage:
        return True
    return target_stage in ALLOWED_TRANSITIONS.get(current_stage, ())
