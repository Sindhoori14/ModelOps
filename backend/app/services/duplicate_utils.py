"""Duplicate row summary helper."""

import pandas as pd


def duplicate_subset_summary(df: pd.DataFrame, subset: list[str] | None = None) -> dict:
    dups = df.duplicated(subset=subset)
    return {"checked_columns": subset or list(df.columns), "duplicate_count": int(dups.sum())}
