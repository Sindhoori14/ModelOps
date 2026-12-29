"""Categorical cardinality and frequency ratio helpers."""

import pandas as pd


def categorical_cardinality(series: pd.Series) -> dict:
    non_null = series.dropna().astype(str)
    total = max(len(non_null), 1)
    vc = non_null.value_counts()
    return {
        "unique_values": int(vc.shape[0]),
        "cardinality_ratio": round(int(vc.shape[0]) / total, 4),
        "mode": str(vc.index[0]) if not vc.empty else None,
        "mode_share": round(int(vc.iloc[0]) / total, 4) if not vc.empty else 0.0,
    }
