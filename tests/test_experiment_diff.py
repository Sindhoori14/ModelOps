"""Tests for experiment diff helpers."""

from app.services.experiment_diff import changed_parameters_only, diff_metrics


def test_changed_parameters_only():
    exps = [
        {"id": "e1", "parameters": {"lr": 0.01, "epochs": 10}, "metrics": {"f1": 0.8}},
        {"id": "e2", "parameters": {"lr": 0.05, "epochs": 10}, "metrics": {"f1": 0.85}},
    ]
    changed = changed_parameters_only(exps)
    assert "lr" in changed
    assert "epochs" not in changed
    assert diff_metrics(exps)["f1"] == {"e1": 0.8, "e2": 0.85}
