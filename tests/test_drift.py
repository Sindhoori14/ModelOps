"""Tests for drift detection helpers."""

from app.services.drift import classify_psi, compute_psi, summarize_feature_drift


def test_classify_psi():
    assert classify_psi(0.05) == "stable"
    assert classify_psi(0.15) == "moderate_drift"
    assert classify_psi(0.30) == "significant_drift"


def test_compute_psi_stable():
    psi = compute_psi([50, 50], [0.2, 0.3, 0.7, 0.8], [0.0, 0.5, 1.0])
    assert psi == 0.0


def test_summarize_feature_drift():
    summary = summarize_feature_drift({"age": 0.04, "income": 0.28, "tenure": 0.12})
    assert summary["overall_status"] == "significant_drift"
    assert summary["max_psi"] == 0.28
    assert summary["drifted_features"] == ["income", "tenure"]
