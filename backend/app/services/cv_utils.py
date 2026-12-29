"""Cross-validation fold bounds helper."""


def resolve_cv_folds(requested_folds: int, n_samples: int, min_class_count: int | None = None) -> int:
    if requested_folds < 2:
        return 0
    limit = min(requested_folds, n_samples)
    if min_class_count is not None:
        limit = min(limit, min_class_count)
    return limit if limit >= 2 else 0
