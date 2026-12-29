"""Leakage-free Scikit-learn preprocessing pipeline builder."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler


def build_preprocessing_transformer(
    X: pd.DataFrame,
    numeric_imputation: str = "median",
    categorical_imputation: str = "most_frequent",
    scaling: str = "standard",
    encoding: str = "onehot",
) -> ColumnTransformer:
    """Build a ColumnTransformer that is ONLY ever fit on training splits."""
    numeric_cols = [str(c) for c in X.select_dtypes(include=[np.number]).columns]
    categorical_cols = [str(c) for c in X.select_dtypes(exclude=[np.number]).columns]

    num_steps: list[tuple[str, Any]] = [("imputer", SimpleImputer(strategy=numeric_imputation))]
    if scaling == "standard":
        num_steps.append(("scaler", StandardScaler()))
    elif scaling == "minmax":
        num_steps.append(("scaler", MinMaxScaler()))

    cat_steps: list[tuple[str, Any]] = [("imputer", SimpleImputer(strategy=categorical_imputation))]
    if encoding == "onehot":
        cat_steps.append(("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)))

    transformers = []
    if numeric_cols:
        transformers.append(("num", Pipeline(num_steps), numeric_cols))
    if categorical_cols:
        transformers.append(("cat", Pipeline(cat_steps), categorical_cols))

    return ColumnTransformer(transformers=transformers, remainder="drop")


def remove_duplicates_safe(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    before = len(df)
    cleaned = df.drop_duplicates().reset_index(drop=True)
    return cleaned, before - len(cleaned)
