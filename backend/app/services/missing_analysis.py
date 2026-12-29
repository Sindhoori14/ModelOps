"""Missing-value severity and completeness scoring."""

import pandas as pd


def analyze_missingness(df: pd.DataFrame) -> dict:
    total_cells = max(int(df.shape[0] * df.shape[1]), 1)
    total_missing = int(df.isna().sum().sum())
    per_col = []
    for col in df.columns:
        cnt = int(df[col].isna().sum())
        ratio = cnt / max(len(df), 1)
        severity = "none" if cnt == 0 else ("high" if ratio >= 0.3 else ("medium" if ratio >= 0.1 else "low"))
        per_col.append({"column": str(col), "missing_count": cnt, "missing_ratio": round(ratio, 4), "severity": severity})
    return {
        "total_cells": total_cells,
        "total_missing": total_missing,
        "completeness_score": round(1.0 - (total_missing / total_cells), 4),
        "columns": per_col,
    }
