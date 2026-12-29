"""Training configuration constants and compatibility validators."""

CLASSIFICATION_NAMES = [
    "logistic_regression",
    "decision_tree",
    "random_forest",
    "svm",
    "knn",
    "gradient_boosting",
]
REGRESSION_NAMES = [
    "linear_regression",
    "decision_tree_regressor",
    "random_forest_regressor",
    "gradient_boosting_regressor",
    "ridge",
    "lasso",
]


def is_compatible(task_type: str, algorithm: str) -> bool:
    if task_type == "classification":
        return algorithm in CLASSIFICATION_NAMES
    if task_type == "regression":
        return algorithm in REGRESSION_NAMES
    return False
