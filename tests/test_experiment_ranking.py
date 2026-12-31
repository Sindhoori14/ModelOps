"""Tests for experiment ranking and champion selection."""

from app.services.experiment_ranking import rank_experiments, select_champion_experiment


def test_rank_experiments_top_k():
    exps = [
        {"id": "a", "metrics": {"f1": 0.80}},
        {"id": "b", "metrics": {"f1": 0.92}},
        {"id": "c", "metrics": {"f1": 0.88}},
    ]
    ranked = rank_experiments(exps, "f1", top_k=2)
    assert [e["id"] for e in ranked] == ["b", "c"]


def test_select_champion_with_tie_breaker():
    exps = [
        {"id": "a", "metrics": {"f1": 0.90, "rmse": 0.25}},
        {"id": "b", "metrics": {"f1": 0.90, "rmse": 0.12}},
    ]
    champ = select_champion_experiment(exps, "f1", tie_breaker_metric="rmse")
    assert champ is not None
    assert champ["id"] == "b"
