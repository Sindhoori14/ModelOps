"""Extended statistical summaries for numeric Series."""

import numpy as np
import pandas as pd


def compute_extended_numeric_stats(series: pd.Series) -> dict:
    clean = series.dropna()
    if clean.empty:
        return {}
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    skew = clean.skew()
    return {
        "count": int(clean.count()),
        "mean": round(float(clean.mean()), 6),
        "std": round(float(clean.std()), 6) if len(clean) > 1 else 0.0,
        "min": round(float(clean.min()), 6),
        "q25": round(q1, 6),
        "median": round(float(clean.median()), 6),
        "q75": round(q3, 6),
        "max": round(float(clean.max()), 6),
        "iqr": round(q3 - q1, 6),
        "skewness": None if np.isnan(skew) else round(float(skew), 6),
    }
