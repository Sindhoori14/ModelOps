"""Rank experiments by target evaluation metric."""

LOWER_IS_BETTER = {"mae", "mse", "rmse"}


def rank_experiments(experiments: list[dict], metric: str) -> list[dict]:
    with_metric = [e for e in experiments if metric in e.get("metrics", {})]
    reverse = metric not in LOWER_IS_BETTER
    return sorted(with_metric, key=lambda e: e["metrics"][metric], reverse=reverse)
