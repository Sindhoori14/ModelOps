"""Compare metric snapshots between candidate and baseline model versions."""


def compute_metric_deltas(baseline: dict[str, float], candidate: dict[str, float]) -> dict[str, float]:
    keys = sorted(set(baseline.keys()) & set(candidate.keys()))
    return {k: round(float(candidate[k]) - float(baseline[k]), 6) for k in keys}


def is_candidate_better(
    baseline: dict[str, float],
    candidate: dict[str, float],
    metric: str,
    *,
    lower_is_better: bool = False,
) -> bool:
    """Return True if candidate improves upon baseline for the given metric."""
    if metric not in baseline or metric not in candidate:
        return False
    delta = float(candidate[metric]) - float(baseline[metric])
    return delta < 0 if lower_is_better else delta > 0
