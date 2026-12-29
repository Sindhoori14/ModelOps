"""Safe model stage transition rules."""

STAGES = ("none", "staging", "production", "archived")


def is_valid_stage(stage: str) -> bool:
    return stage in STAGES
