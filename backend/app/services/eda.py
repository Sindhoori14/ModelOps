"""Real data exploration calculations using Pandas and NumPy."""

import numpy as np
import pandas as pd


def compute_type_breakdown(df: pd.DataFrame) -> list[dict]:
    result = []
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_bool_dtype(s):
            t = "boolean"
        elif pd.api.types.is_numeric_dtype(s):
            t = "integer" if pd.api.types.is_integer_dtype(s) else "float"
        elif pd.api.types.is_datetime64_any_dtype(s):
            t = "datetime"
        elif s.nunique(dropna=True) <= 20:
            t = "categorical"
        else:
            t = "text"
        result.append({"column": str(col), "inferred_type": t, "dtype": str(s.dtype), "unique_count": int(s.nunique(dropna=True))})
    return result


def compute_duplicate_analysis(df: pd.DataFrame) -> dict:
    dup_mask = df.duplicated(keep=False)
    dup_rows = int(df.duplicated().sum())
    return {
        "total_rows": int(len(df)),
        "duplicate_rows_excess": dup_rows,
        "duplicate_ratio": round(dup_rows / max(len(df), 1), 4),
        "involved_row_count": int(dup_mask.sum()),
    }


def compute_numeric_distributions(df: pd.DataFrame, bins: int = 10) -> dict:
    distributions: dict[str, dict] = {}
    for col in df.select_dtypes(include=[np.number]).columns:
        vals = df[col].dropna()
        if vals.empty:
            continue
        counts, edges = np.histogram(vals, bins=min(bins, max(int(vals.nunique()), 1)))
        distributions[str(col)] = {
            "counts": [int(c) for c in counts],
            "bin_edges": [round(float(e), 4) for e in edges],
            "mean": round(float(vals.mean()), 4),
            "median": round(float(vals.median()), 4),
            "std": round(float(vals.std()), 4) if len(vals) > 1 else 0.0,
        }
    return distributions


def compute_categorical_distributions(df: pd.DataFrame, top_n: int = 10) -> dict:
    distributions: dict[str, list[dict]] = {}
    for col in df.select_dtypes(exclude=[np.number]).columns:
        vc = df[col].dropna().astype(str).value_counts().head(top_n)
        distributions[str(col)] = [{"value": str(k), "count": int(v)} for k, v in vc.items()]
    return distributions


def compute_correlation_matrix(df: pd.DataFrame) -> dict:
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return {"columns": [str(c) for c in num_df.columns], "matrix": []}
    corr = num_df.corr().fillna(0.0).round(4)
    return {
        "columns": [str(c) for c in corr.columns],
        "matrix": corr.values.tolist(),
    }


def compute_outliers_iqr(df: pd.DataFrame) -> dict:
    report: dict[str, dict] = {}
    for col in df.select_dtypes(include=[np.number]).columns:
        vals = df[col].dropna()
        if len(vals) < 4:
            continue
        q1 = float(vals.quantile(0.25))
        q3 = float(vals.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = vals[(vals < lower) | (vals > upper)]
        report[str(col)] = {
            "outlier_count": int(len(outliers)),
            "lower_bound": round(lower, 4),
            "upper_bound": round(upper, 4),
            "q1": round(q1, 4),
            "q3": round(q3, 4),
        }
    return report
