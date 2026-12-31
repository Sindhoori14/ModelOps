"""Statistical data drift detection (Population Stability Index & KS test).

NOTE: Data drift measures changes in input feature distributions relative to the training baseline.
It does NOT prove concept drift or model performance degradation without ground-truth labels.
"""

import numpy as np
from scipy.stats import ks_2samp


def compute_psi(expected_counts: list[int], actual_values: list[float], bin_edges: list[float]) -> float:
    """Compute Population Stability Index (PSI) for a numeric feature."""
    if not expected_counts or not actual_values or len(bin_edges) < 2:
        return 0.0
    exp_arr = np.asarray(expected_counts, dtype=float)
    exp_pct = np.clip(exp_arr / max(exp_arr.sum(), 1.0), 1e-4, 1.0)

    act_counts, _ = np.histogram(np.asarray(actual_values, dtype=float), bins=np.asarray(bin_edges, dtype=float))
    act_pct = np.clip(act_counts / max(act_counts.sum(), 1.0), 1e-4, 1.0)

    psi = float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))
    return round(max(psi, 0.0), 6)


def classify_psi(psi_value: float) -> str:
    if psi_value >= 0.25:
        return "significant_drift"
    if psi_value >= 0.10:
        return "moderate_drift"
    return "stable"


def compute_ks_drift(reference_sample: list[float], current_values: list[float]) -> dict:
    if len(reference_sample) < 3 or len(current_values) < 3:
        return {"ks_statistic": 0.0, "p_value": 1.0, "drifted": False}
    stat, p_val = ks_2samp(reference_sample, current_values)
    return {
        "ks_statistic": round(float(stat), 6),
        "p_value": round(float(p_val), 6),
        "drifted": bool(p_val < 0.05),
    }


def summarize_feature_drift(feature_psi: dict[str, float]) -> dict[str, object]:
    """Summarize PSI drift across multiple features."""
    if not feature_psi:
        return {"overall_status": "stable", "max_psi": 0.0, "drifted_features": []}
    drifted = [name for name, psi in feature_psi.items() if psi >= 0.10]
    max_psi = max(feature_psi.values())
    return {
        "overall_status": classify_psi(max_psi),
        "max_psi": round(float(max_psi), 6),
        "drifted_features": sorted(drifted),
    }
