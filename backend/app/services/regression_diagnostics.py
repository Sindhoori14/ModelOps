"""Regression residual summary helper."""

import numpy as np


def residual_summary(y_true: list[float], y_pred: list[float]) -> dict:
    residuals = np.asarray(y_true, dtype=float) - np.asarray(y_pred, dtype=float)
    if residuals.size == 0:
        return {}
    return {
        "mean_residual": round(float(np.mean(residuals)), 6),
        "std_residual": round(float(np.std(residuals)), 6),
        "max_abs_error": round(float(np.max(np.abs(residuals))), 6),
    }
