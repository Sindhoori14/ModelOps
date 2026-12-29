"""Missing-value imputation strategy registry."""

NUMERIC_IMPUTATION_STRATEGIES = {"mean", "median", "most_frequent"}
CATEGORICAL_IMPUTATION_STRATEGIES = {"most_frequent", "constant"}


def validate_imputation(numeric_strategy: str, categorical_strategy: str) -> None:
    if numeric_strategy not in NUMERIC_IMPUTATION_STRATEGIES:
        raise ValueError(f"Unsupported numeric imputation strategy: {numeric_strategy}")
    if categorical_strategy not in CATEGORICAL_IMPUTATION_STRATEGIES:
        raise ValueError(f"Unsupported categorical imputation strategy: {categorical_strategy}")
