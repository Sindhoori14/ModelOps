"""Rank experiments by target evaluation metric."""

LOWER_IS_BETTER = {"mae", "mse", "rmse"}


def rank_experiments(experiments: list[dict], metric: str, top_k: int | None = None) -> list[dict]:
    with_metric = [e for e in experiments if metric in e.get("metrics", {})]
    reverse = metric not in LOWER_IS_BETTER
    ranked = sorted(with_metric, key=lambda e: e["metrics"][metric], reverse=reverse)
    return ranked[:top_k] if top_k is not None else ranked


def select_champion_experiment(
    experiments: list[dict],
    primary_metric: str,
    tie_breaker_metric: str | None = None,
) -> dict | None:
    """Select the best experiment, optionally breaking ties with a secondary metric."""
    ranked = rank_experiments(experiments, primary_metric)
    if not ranked:
        return None
    if not tie_breaker_metric:
        return ranked[0]
    best_val = ranked[0]["metrics"][primary_metric]
    tied = [e for e in ranked if e["metrics"][primary_metric] == best_val]
    if len(tied) == 1:
        return tied[0]
    tie_ranked = rank_experiments(tied, tie_breaker_metric)
    return tie_ranked[0] if tie_ranked else tied[0]
