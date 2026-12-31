"""Tests for deployment status helpers."""

from app.services.deployment_status import can_serve_traffic, is_valid_deployment_status


def test_deployment_status_helpers():
    assert is_valid_deployment_status("active") is True
    assert is_valid_deployment_status("unknown") is False
    assert can_serve_traffic("active") is True
    assert can_serve_traffic("paused") is False
