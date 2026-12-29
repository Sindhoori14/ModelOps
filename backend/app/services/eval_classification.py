"""Edge-case-safe classification evaluation helpers."""

from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score


def compute_classification_metrics(y_true, y_pred, average: str = "weighted") -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 6),
        "precision": round(float(precision_score(y_true, y_pred, average=average, zero_division=0)), 6),
        "recall": round(float(recall_score(y_true, y_pred, average=average, zero_division=0)), 6),
        "f1_score": round(float(f1_score(y_true, y_pred, average=average, zero_division=0)), 6),
    }
