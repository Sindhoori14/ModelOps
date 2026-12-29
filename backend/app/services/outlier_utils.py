"""Outlier detection and IQR clipping helpers."""

import numpy as np
import pandas as pd


def detect_outliers_zscore(series: pd.Series, z_threshold: float = 3.0) -> int:
    clean = series.dropna()
    if len(clean) < 2:
        return 0
    std = float(clean.std())
    if std == 0:
        return 0
    z = np.abs((clean - float(clean.mean())) / std)
    return int((z > z_threshold).sum())


def clip_series_iqr(series: pd.Series, multiplier: float = 1.5) -> pd.Series:
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    return series.clip(lower=q1 - multiplier * iqr, upper=q3 + multiplier * iqr)
