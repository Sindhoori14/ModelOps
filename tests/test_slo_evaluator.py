"""Tests for deployment SLO evaluation and health grading."""

from app.services.slo_evaluator import (
    SLOThresholds,
    compute_error_burn_rate,
    evaluate_deployment_slo,
)


def test_insufficient_data_when_below_min_samples():
    res = evaluate_deployment_slo([12.0, 15.0], 0, thresholds=SLOThresholds(min_samples=10))
    assert res["status"] == "insufficient_data"
    assert res["slo_met"] is None
    assert res["error_budget_remaining_pct"] is None


def test_healthy_deployment_meets_all_slos():
    latencies = [20.0 + i for i in range(25)]
    res = evaluate_deployment_slo(latencies, error_count=0, max_observed_psi=0.05)
    assert res["status"] == "healthy"
    assert res["slo_met"] is True
    assert res["breaches"] == []
    assert res["error_budget_remaining_pct"] == 100.0


def test_degraded_deployment_flags_latency_and_moderate_drift():
    latencies = [300.0] * 25
    res = evaluate_deployment_slo(latencies, error_count=0, max_observed_psi=0.15)
    assert res["status"] == "degraded"
    assert res["slo_met"] is False
    assert any(b["metric"] == "p95_latency_ms" for b in res["breaches"])
    assert any("moderate input drift" in w.lower() for w in res["warnings"])


def test_critical_deployment_on_high_error_rate_and_significant_drift():
    latencies = [50.0] * 20
    res = evaluate_deployment_slo(latencies, error_count=4, max_observed_psi=0.31)
    assert res["status"] == "critical"
    assert res["slo_met"] is False
    metrics = {b["metric"] for b in res["breaches"]}
    assert "error_rate" in metrics
    assert "max_observed_psi" in metrics
    assert res["error_budget_remaining_pct"] == 0.0


def test_compute_error_burn_rate():
    assert compute_error_burn_rate(0.01, 0.02) == {"burn_rate": 0.5, "severity": "normal"}
    assert compute_error_burn_rate(0.02, 0.02) == {"burn_rate": 1.0, "severity": "elevated"}
    assert compute_error_burn_rate(0.05, 0.02) == {"burn_rate": 2.5, "severity": "critical"}
