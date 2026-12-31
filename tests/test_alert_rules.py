"""Tests for alert rules evaluation and cooldown suppression."""

from app.services.alert_rules import evaluate_alert_rules, should_suppress_alert


def test_evaluate_alert_rules():
    assert evaluate_alert_rules(psi=0.02, error_rate=0.01, p95_latency_ms=100.0) == []
    alerts = evaluate_alert_rules(psi=0.30, error_rate=0.08, p95_latency_ms=600.0)
    assert len(alerts) == 3
    assert alerts[0]["severity"] == "critical"


def test_should_suppress_alert():
    assert should_suppress_alert(None, 1000.0) is False
    assert should_suppress_alert(900.0, 1000.0, cooldown_seconds=300.0) is True
    assert should_suppress_alert(600.0, 1000.0, cooldown_seconds=300.0) is False
