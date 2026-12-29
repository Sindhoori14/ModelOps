"""Extract top correlated numeric feature pairs."""

import numpy as np
import pandas as pd


def top_correlated_pairs(df: pd.DataFrame, threshold: float = 0.7) -> list[dict]:
    num = df.select_dtypes(include=[np.number])
    if num.shape[1] < 2:
        return []
    corr = num.corr().fillna(0.0)
    cols = list(corr.columns)
    pairs = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            val = float(corr.iloc[i, j])
            if abs(val) >= threshold:
                pairs.append({"feature_a": str(cols[i]), "feature_b": str(cols[j]), "correlation": round(val, 4)})
    return sorted(pairs, key=lambda x: abs(x["correlation"]), reverse=True)
