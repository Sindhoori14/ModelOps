"""Inference payload and batch validation against a model version's feature schema."""

from __future__ import annotations

import math
from typing import Any

NUMERIC_TYPES = {"int", "integer", "float", "double", "number", "numeric"}
BOOL_TYPES = {"bool", "boolean"}
STRING_TYPES = {"str", "string", "text", "categorical", "object"}


def _expected_type(spec: Any) -> str:
    if isinstance(spec, dict):
        raw = spec.get("inferred_type") or spec.get("type") or spec.get("dtype") or "any"
    else:
        raw = str(spec)
    return str(raw).strip().lower()


def _is_required(spec: Any) -> bool:
    if isinstance(spec, dict) and "required" in spec:
        return bool(spec["required"])
    return True


def _validate_value_type(value: Any, expected: str) -> tuple[bool, bool, str | None]:
    """Return (is_valid, was_coerced, error_message)."""
    if expected in {"any", ""}:
        return True, False, None

    if expected in BOOL_TYPES:
        if isinstance(value, bool):
            return True, False, None
        if isinstance(value, str) and value.strip().lower() in {"true", "false"}:
            return True, True, None
        return False, False, f"expected boolean, got {type(value).__name__}"

    if expected in NUMERIC_TYPES:
        if isinstance(value, bool):
            return False, False, "boolean is not a valid numeric feature value"
        if isinstance(value, (int, float)):
            if not math.isfinite(float(value)):
                return False, False, "non-finite numeric value (NaN/Inf)"
            return True, False, None
        if isinstance(value, str):
            try:
                parsed = float(value.strip())
            except ValueError:
                return False, False, f"cannot coerce string '{value}' to numeric"
            if not math.isfinite(parsed):
                return False, False, "non-finite numeric value (NaN/Inf)"
            return True, True, None
        return False, False, f"expected numeric, got {type(value).__name__}"

    if expected in STRING_TYPES:
        if isinstance(value, str):
            return True, False, None
        return False, False, f"expected string/categorical, got {type(value).__name__}"

    return True, False, None


def _check_numeric_range(
    name: str,
    value: Any,
    ref_stats: dict[str, Any] | None,
    z_threshold: float = 4.0,
) -> dict[str, Any] | None:
    if not ref_stats or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None

    min_val = ref_stats.get("min")
    max_val = ref_stats.get("max")
    mean_val = ref_stats.get("mean")
    std_val = ref_stats.get("std")

    if isinstance(min_val, (int, float)) and num < float(min_val):
        return {"feature": name, "reason": "below_training_min", "value": num, "min": float(min_val)}
    if isinstance(max_val, (int, float)) and num > float(max_val):
        return {"feature": name, "reason": "above_training_max", "value": num, "max": float(max_val)}
    if (
        isinstance(mean_val, (int, float))
        and isinstance(std_val, (int, float))
        and float(std_val) > 0
    ):
        z_score = abs(num - float(mean_val)) / float(std_val)
        if z_score > z_threshold:
            return {
                "feature": name,
                "reason": "extreme_z_score",
                "value": num,
                "z_score": round(z_score, 3),
            }
    return None


def validate_feature_payload(
    payload: dict[str, Any],
    feature_schema: dict[str, Any],
    *,
    reference_stats: dict[str, Any] | None = None,
    allow_extra: bool = True,
) -> dict[str, Any]:
    """Validate a single inference record against a model feature schema."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    coerced_fields: list[str] = []
    out_of_range: list[dict[str, Any]] = []
    ref_map = reference_stats or {}

    if not isinstance(payload, dict):
        return {
            "valid": False,
            "errors": [{"feature": "*", "message": "Payload must be a JSON object"}],
            "warnings": [],
            "coerced_fields": [],
            "out_of_range_features": [],
        }

    for name, spec in feature_schema.items():
        if name not in payload or payload[name] is None:
            if _is_required(spec):
                errors.append({"feature": name, "message": "Required feature is missing or null"})
            continue

        expected = _expected_type(spec)
        value = payload[name]
        ok, coerced, err = _validate_value_type(value, expected)
        if not ok:
            errors.append({"feature": name, "message": err or "Invalid feature type"})
            continue
        if coerced:
            coerced_fields.append(name)

        if expected in NUMERIC_TYPES:
            feat_ref = ref_map.get(name) if isinstance(ref_map.get(name), dict) else None
            range_issue = _check_numeric_range(name, value, feat_ref)
            if range_issue:
                out_of_range.append(range_issue)
                warnings.append(
                    {"feature": name, "message": f"Numeric value outside baseline ({range_issue['reason']})"}
                )

    extra_fields = sorted(set(payload.keys()) - set(feature_schema.keys()))
    for extra in extra_fields:
        if allow_extra:
            warnings.append({"feature": extra, "message": "Unexpected extra feature will be ignored"})
        else:
            errors.append({"feature": extra, "message": "Unexpected extra feature is not allowed"})

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "coerced_fields": sorted(coerced_fields),
        "out_of_range_features": out_of_range,
    }


def validate_feature_batch(
    records: list[dict[str, Any]],
    feature_schema: dict[str, Any],
    *,
    reference_stats: dict[str, Any] | None = None,
    allow_extra: bool = True,
) -> dict[str, Any]:
    """Validate a batch of inference records and return aggregate diagnostics."""
    results: list[dict[str, Any]] = []
    invalid_indices: list[int] = []
    for idx, rec in enumerate(records):
        res = validate_feature_payload(
            rec,
            feature_schema,
            reference_stats=reference_stats,
            allow_extra=allow_extra,
        )
        results.append(res)
        if not res["valid"]:
            invalid_indices.append(idx)

    total = len(records)
    invalid_count = len(invalid_indices)
    return {
        "total_records": total,
        "valid_records": total - invalid_count,
        "invalid_records": invalid_count,
        "invalid_indices": invalid_indices,
        "pass_rate": round((total - invalid_count) / max(total, 1), 4) if total else 1.0,
        "results": results,
    }


def summarize_feature_contract(feature_schema: dict[str, Any]) -> dict[str, Any]:
    """Return a summary of feature count, required features, and type breakdown."""
    required = sorted(name for name, spec in feature_schema.items() if spec.get("required", True))
    types: dict[str, int] = {}
    for spec in feature_schema.values():
        ftype = str(spec.get("type", "unknown"))
        types[ftype] = types.get(ftype, 0) + 1
    return {
        "total_features": len(feature_schema),
        "required_features": required,
        "type_counts": types,
    }
