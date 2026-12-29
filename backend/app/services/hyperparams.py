"""Recommended default hyperparameters for supported Scikit-learn algorithms."""

DEFAULT_HYPERPARAMETERS: dict[str, dict] = {
    "logistic_regression": {"C": 1.0},
    "decision_tree": {"max_depth": 6},
    "random_forest": {"n_estimators": 100, "max_depth": 10},
    "svm": {"C": 1.0, "kernel": "rbf"},
    "knn": {"n_neighbors": 5},
    "gradient_boosting": {"n_estimators": 100, "learning_rate": 0.1},
    "linear_regression": {},
    "decision_tree_regressor": {"max_depth": 6},
    "random_forest_regressor": {"n_estimators": 100, "max_depth": 10},
    "gradient_boosting_regressor": {"n_estimators": 100, "learning_rate": 0.1},
    "ridge": {"alpha": 1.0},
    "lasso": {"alpha": 0.1},
}
