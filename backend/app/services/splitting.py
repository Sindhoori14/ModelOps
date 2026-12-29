"""Safe train-test splitting utilities."""

from sklearn.model_selection import train_test_split


def safe_split(X, y, task_type: str, test_size: float = 0.2, random_seed: int = 42):
    stratify = y if task_type == "classification" and y.value_counts().min() >= 2 else None
    return train_test_split(X, y, test_size=test_size, random_state=random_seed, stratify=stratify)
