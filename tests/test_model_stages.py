"""Tests for model stage transition rules."""

from app.services.model_stages import is_valid_stage, validate_stage_transition


def test_is_valid_stage():
    assert is_valid_stage("production") is True
    assert is_valid_stage("invalid") is False


def test_validate_stage_transition():
    assert validate_stage_transition("none", "staging") is True
    assert validate_stage_transition("none", "production") is False
    assert validate_stage_transition("staging", "production") is True
    assert validate_stage_transition("production", "archived") is True
    assert validate_stage_transition("archived", "production") is False
    assert validate_stage_transition("staging", "staging") is True
