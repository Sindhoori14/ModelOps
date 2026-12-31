"""Tests for dataset schema fingerprinting."""

from app.services.dataset_fingerprint import compute_schema_fingerprint, verify_schema_fingerprint


def test_schema_fingerprint_order_independent():
    cols_a = [{"name": "age", "inferred_type": "numeric"}, {"name": "city", "inferred_type": "categorical"}]
    cols_b = [{"name": "city", "inferred_type": "categorical"}, {"name": "age", "inferred_type": "numeric"}]
    fp = compute_schema_fingerprint(cols_a)
    assert verify_schema_fingerprint(cols_b, fp) is True
    assert verify_schema_fingerprint(cols_a, "invalid") is False
