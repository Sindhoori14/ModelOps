"""Tests for model comparison helpers."""

from app.services.model_compare import compute_metric_deltas, is_candidate_better


def test_compute_metric_deltas():
    deltas = compute_metric_deltas({"f1": 0.80, "rmse": 0.25}, {"f1": 0.85, "rmse": 0.20})
    assert deltas == {"f1": 0.05, "rmse": -0.05}


def test_is_candidate_better():
    base = {"f1": 0.80, "rmse": 0.25}
    cand = {"f1": 0.85, "rmse": 0.20}
    assert is_candidate_better(base, cand, "f1") is True
    assert is_candidate_better(base, cand, "rmse", lower_is_better=True) is True
    assert is_candidate_better(base, cand, "missing") is False
