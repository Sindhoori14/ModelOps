"""Tests for API sorting allowlist and direction helpers."""

from app.services.sorting import (
    DATASET_SORT_FIELDS,
    normalize_sort_direction,
    validate_sort_field,
)


def test_sorting_helpers():
    assert validate_sort_field("name", DATASET_SORT_FIELDS) == "name"
    assert validate_sort_field("drop_table", DATASET_SORT_FIELDS) == "created_at"
    assert normalize_sort_direction(" ASC ") == "asc"
    assert normalize_sort_direction("invalid") == "desc"
