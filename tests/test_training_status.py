"""Tests for training status transition helpers."""

from app.services.training_status import can_transition, is_active_status, is_terminal_status


def test_training_status_helpers():
    assert can_transition("pending", "running") is True
    assert can_transition("completed", "running") is False
    assert is_terminal_status("completed") is True
    assert is_terminal_status("running") is False
    assert is_active_status("pending") is True
    assert is_active_status("failed") is False
