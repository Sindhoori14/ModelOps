"""Compare metric snapshots between candidate and baseline model versions."""


def compute_metric_deltas(baseline: dict[str, float], candidate: dict[str, float]) -> dict[str, float]:
    keys = sorted(set(baseline.keys()) & set(candidate.keys()))
    return {k: round(float(candidate[k]) - float(baseline[k]), 6) for k in keys}
