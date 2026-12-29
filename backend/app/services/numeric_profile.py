"""Quantile and histogram binning helpers for numeric features."""

import numpy as np
import pandas as pd


def percentile_profile(series: pd.Series) -> dict:
    clean = series.dropna()
    if clean.empty:
        return {}
    qs = np.percentile(clean, [0, 5, 25, 50, 75, 95, 100])
    return {f"p{p}": round(float(v), 4) for p, v in zip([0, 5, 25, 50, 75, 95, 100], qs)}
