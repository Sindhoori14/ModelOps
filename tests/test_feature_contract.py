"""Tests for inference payload and batch feature-contract validation."""

from app.services.feature_contract import (
    summarize_feature_contract,
    validate_feature_batch,
    validate_feature_payload,
)


SCHEMA = {
    "age": {"type": "integer", "required": True},
    "income": {"type": "float", "required": True},
    "segment": {"type": "categorical", "required": False},
    "active": {"type": "boolean", "required": True},
}
REF_STATS = {
    "age": {"min": 18, "max": 85, "mean": 42.0, "std": 10.0},
    "income": {"min": 10000.0, "max": 250000.0, "mean": 65000.0, "std": 20000.0},
}


def test_valid_payload_passes_and_notes_coercion():
    res = validate_feature_payload(
        {"age": "35", "income": 70000.5, "active": True},
        SCHEMA,
        reference_stats=REF_STATS,
    )
    assert res["valid"] is True
    assert res["coerced_fields"] == ["age"]
    assert res["errors"] == []


def test_rejects_missing_required_and_non_finite_values():
    res = validate_feature_payload(
        {"income": float("nan"), "active": "yes"},
        SCHEMA,
        reference_stats=REF_STATS,
    )
    assert res["valid"] is False
    error_features = {e["feature"] for e in res["errors"]}
    assert error_features == {"age", "income", "active"}


def test_warns_on_out_of_range_numeric_and_extra_features():
    res = validate_feature_payload(
        {"age": 120, "income": 50000, "active": True, "extra": "x"},
        SCHEMA,
        reference_stats=REF_STATS,
        allow_extra=True,
    )
    assert res["valid"] is True
    assert any(item["reason"] == "above_training_max" for item in res["out_of_range_features"])
    assert any(w["feature"] == "extra" for w in res["warnings"])


def test_validate_feature_batch_aggregates_invalid_indices():
    batch = validate_feature_batch(
        [
            {"age": 30, "income": 50000, "active": True},
            {"age": True, "income": 50000, "active": True},
        ],
        SCHEMA,
        reference_stats=REF_STATS,
    )
    assert batch["total_records"] == 2
    assert batch["valid_records"] == 1
    assert batch["invalid_records"] == 1
    assert batch["invalid_indices"] == [1]
    assert batch["pass_rate"] == 0.5


def test_summarize_feature_contract():
    schema = {
        "age": {"type": "numeric", "required": True},
        "city": {"type": "categorical", "required": False},
    }
    summary = summarize_feature_contract(schema)
    assert summary["total_features"] == 2
    assert summary["required_features"] == ["age"]
    assert summary["type_counts"] == {"numeric": 1, "categorical": 1}
