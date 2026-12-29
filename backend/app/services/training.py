"""Real Scikit-learn model training, evaluation, cross-validation, and safe artifact serialization."""

import hashlib
import io
import time
import uuid
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from app.core.errors import ModelOpsError
from app.services.preprocessing import build_preprocessing_transformer, remove_duplicates_safe
from app.services.storage import storage_backend

CLASSIFICATION_ALGORITHMS = {
    "logistic_regression": lambda params, seed: LogisticRegression(max_iter=1000, random_state=seed, **params),
    "decision_tree": lambda params, seed: DecisionTreeClassifier(random_state=seed, **params),
    "random_forest": lambda params, seed: RandomForestClassifier(random_state=seed, **params),
    "svm": lambda params, seed: SVC(probability=True, random_state=seed, **params),
    "knn": lambda params, _seed: KNeighborsClassifier(**params),
    "gradient_boosting": lambda params, seed: GradientBoostingClassifier(random_state=seed, **params),
}

REGRESSION_ALGORITHMS = {
    "linear_regression": lambda params, _seed: LinearRegression(**params),
    "decision_tree_regressor": lambda params, seed: DecisionTreeRegressor(random_state=seed, **params),
    "random_forest_regressor": lambda params, seed: RandomForestRegressor(random_state=seed, **params),
    "gradient_boosting_regressor": lambda params, seed: GradientBoostingRegressor(random_state=seed, **params),
    "ridge": lambda params, seed: Ridge(random_state=seed, **params),
    "lasso": lambda params, seed: Lasso(random_state=seed, **params),
}


def build_estimator(task_type: str, algorithm: str, hyperparameters: dict[str, Any], random_seed: int):
    if task_type == "classification":
        if algorithm not in CLASSIFICATION_ALGORITHMS:
            raise ModelOpsError(
                f"Algorithm '{algorithm}' is not valid for classification. Allowed: {sorted(CLASSIFICATION_ALGORITHMS)}",
                code="INVALID_ALGORITHM_TASK",
                status_code=400,
            )
        return CLASSIFICATION_ALGORITHMS[algorithm](hyperparameters, random_seed)
    if task_type == "regression":
        if algorithm not in REGRESSION_ALGORITHMS:
            raise ModelOpsError(
                f"Algorithm '{algorithm}' is not valid for regression. Allowed: {sorted(REGRESSION_ALGORITHMS)}",
                code="INVALID_ALGORITHM_TASK",
                status_code=400,
            )
        return REGRESSION_ALGORITHMS[algorithm](hyperparameters, random_seed)
    raise ModelOpsError(f"Unsupported task_type '{task_type}'", code="INVALID_TASK_TYPE", status_code=400)


def _compute_reference_stats(X_train: pd.DataFrame) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    for col in X_train.columns:
        s = X_train[col].dropna()
        if pd.api.types.is_numeric_dtype(s) and not s.empty:
            counts, edges = np.histogram(s, bins=min(10, max(int(s.nunique()), 1)))
            stats[str(col)] = {
                "type": "numeric",
                "mean": round(float(s.mean()), 6),
                "std": round(float(s.std()), 6) if len(s) > 1 else 0.0,
                "min": round(float(s.min()), 6),
                "max": round(float(s.max()), 6),
                "sample_values": [float(v) for v in s.head(200).tolist()],
                "bin_edges": [float(e) for e in edges],
                "hist_counts": [int(c) for c in counts],
            }
        elif not s.empty:
            vc = s.astype(str).value_counts(normalize=True).head(20).to_dict()
            stats[str(col)] = {
                "type": "categorical",
                "proportions": {str(k): round(float(v), 6) for k, v in vc.items()},
            }
    return stats


def _extract_feature_importance(pipeline: Pipeline, fallback_features: list[str]) -> list[dict]:
    model = pipeline.named_steps["model"]
    pre = pipeline.named_steps["preprocessor"]
    try:
        names = list(pre.get_feature_names_out())
    except Exception:
        names = fallback_features
    importances = None
    if hasattr(model, "feature_importances_"):
        importances = np.asarray(model.feature_importances_, dtype=float)
    elif hasattr(model, "coef_"):
        coef = np.asarray(model.coef_, dtype=float)
        importances = np.mean(np.abs(coef), axis=0) if coef.ndim > 1 else np.abs(coef)
    if importances is None or len(importances) != len(names):
        return []
    pairs = [{"feature": str(n), "importance": round(float(v), 6)} for n, v in zip(names, importances)]
    return sorted(pairs, key=lambda x: x["importance"], reverse=True)[:30]


def train_and_evaluate(
    df: pd.DataFrame,
    org_id: str,
    experiment_id: str,
    task_type: str,
    algorithm: str,
    target_column: str,
    feature_columns: list[str],
    hyperparameters: dict[str, Any] | None = None,
    test_size: float = 0.2,
    random_seed: int = 42,
    cv_folds: int = 0,
    preprocessing_cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Train a real Scikit-learn Pipeline, evaluate metrics, compute CV, and persist artifact."""
    start = time.perf_counter()
    hyperparameters = hyperparameters or {}
    cfg = preprocessing_cfg or {}

    if target_column not in df.columns:
        raise ModelOpsError(f"Target column '{target_column}' not found in dataset", code="INVALID_TARGET", status_code=400)
    missing_features = [c for c in feature_columns if c not in df.columns]
    if missing_features:
        raise ModelOpsError(f"Feature columns missing: {missing_features}", code="INVALID_FEATURES", status_code=400)
    if target_column in feature_columns:
        raise ModelOpsError("Target column cannot be included in feature_columns", code="TARGET_LEAKAGE", status_code=400)

    work_df = df[feature_columns + [target_column]].dropna(subset=[target_column]).copy()
    if cfg.get("drop_duplicates", False):
        work_df, _ = remove_duplicates_safe(work_df)
    if len(work_df) < 6:
        raise ModelOpsError("Dataset has too few valid rows for training (minimum 6)", code="INSUFFICIENT_DATA", status_code=400)

    X = work_df[feature_columns]
    y = work_df[target_column]

    stratify = None
    if task_type == "classification":
        vc = y.value_counts()
        if len(vc) < 2:
            raise ModelOpsError("Classification target must contain at least 2 distinct classes", code="SINGLE_CLASS", status_code=400)
        if vc.min() >= 2:
            stratify = y

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_seed, stratify=stratify
    )

    preprocessor = build_preprocessing_transformer(
        X_train,
        numeric_imputation=cfg.get("numeric_imputation", "median"),
        categorical_imputation=cfg.get("categorical_imputation", "most_frequent"),
        scaling=cfg.get("scaling", "standard"),
        encoding=cfg.get("encoding", "onehot"),
    )
    estimator = build_estimator(task_type, algorithm, hyperparameters, random_seed)
    pipeline = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    metrics: dict[str, float] = {}
    evaluation: dict[str, Any] = {}

    if task_type == "classification":
        avg = "binary" if y.nunique() == 2 and set(pd.unique(y)).issubset({0, 1}) else "weighted"
        metrics["accuracy"] = round(float(accuracy_score(y_test, y_pred)), 6)
        metrics["precision"] = round(float(precision_score(y_test, y_pred, average=avg, zero_division=0)), 6)
        metrics["recall"] = round(float(recall_score(y_test, y_pred, average=avg, zero_division=0)), 6)
        metrics["f1_score"] = round(float(f1_score(y_test, y_pred, average=avg, zero_division=0)), 6)
        if hasattr(pipeline, "predict_proba") and y.nunique() == 2 and y_test.nunique() == 2:
            try:
                probs = pipeline.predict_proba(X_test)[:, 1]
                metrics["roc_auc"] = round(float(roc_auc_score(y_test, probs)), 6)
            except Exception:
                pass
        labels = sorted([str(lbl) for lbl in pd.unique(pd.concat([y_test, pd.Series(y_pred)]))])
        cm = confusion_matrix(y_test.astype(str), pd.Series(y_pred).astype(str), labels=labels)
        evaluation["confusion_matrix"] = {"labels": labels, "matrix": cm.tolist()}
        evaluation["classification_report"] = classification_report(
            y_test.astype(str), pd.Series(y_pred).astype(str), output_dict=True, zero_division=0
        )
        evaluation["sample_predictions"] = [
            {"actual": str(a), "predicted": str(p)}
            for a, p in list(zip(y_test.tolist(), y_pred.tolist()))[:20]
        ]
    else:
        mse = float(mean_squared_error(y_test, y_pred))
        metrics["mae"] = round(float(mean_absolute_error(y_test, y_pred)), 6)
        metrics["mse"] = round(mse, 6)
        metrics["rmse"] = round(float(np.sqrt(mse)), 6)
        metrics["r2"] = round(float(r2_score(y_test, y_pred)), 6)
        evaluation["actual_vs_predicted"] = [
            {"actual": round(float(a), 6), "predicted": round(float(p), 6)}
            for a, p in list(zip(y_test.tolist(), y_pred.tolist()))[:30]
        ]

    if cv_folds and cv_folds >= 2:
        scoring = "accuracy" if task_type == "classification" else "r2"
        max_folds = min(cv_folds, len(y_train))
        if task_type == "classification":
            max_folds = min(max_folds, int(y_train.value_counts().min()))
        if max_folds >= 2:
            cv_scores = cross_val_score(pipeline, X_train, y_train, cv=max_folds, scoring=scoring)
            metrics["cv_mean"] = round(float(np.mean(cv_scores)), 6)
            metrics["cv_std"] = round(float(np.std(cv_scores)), 6)
            evaluation["cv_scores"] = [round(float(s), 6) for s in cv_scores.tolist()]

    evaluation["feature_importance"] = _extract_feature_importance(pipeline, feature_columns)

    # Serialize pipeline safely to memory buffer then persist via root-jailed storage backend
    buf = io.BytesIO()
    joblib.dump(pipeline, buf)
    artifact_bytes = buf.getvalue()
    artifact_name = f"{experiment_id}_{uuid.uuid4().hex[:8]}.joblib"
    rel_path, checksum, size_bytes = storage_backend.save_bytes("models", org_id, artifact_name, artifact_bytes)
    duration = round(time.perf_counter() - start, 4)

    feature_schema = {
        col: ("numeric" if pd.api.types.is_numeric_dtype(X_train[col]) else "categorical")
        for col in feature_columns
    }
    reference_stats = _compute_reference_stats(X_train)

    return {
        "metrics": metrics,
        "evaluation": evaluation,
        "duration_seconds": duration,
        "artifact": {
            "storage_path": rel_path,
            "checksum_sha256": checksum,
            "file_size_bytes": size_bytes,
            "schema_metadata": {
                "feature_columns": feature_columns,
                "feature_schema": feature_schema,
                "target_column": target_column,
                "task_type": task_type,
                "reference_stats": reference_stats,
            },
        },
        "logs": f"Trained {algorithm} ({task_type}) on {len(X_train)} train / {len(X_test)} test rows in {duration}s.",
    }
