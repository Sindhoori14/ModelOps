"""Dataset schema fingerprinting for lineage and reproducibility."""

import hashlib
import json


def compute_schema_fingerprint(columns: list[dict]) -> str:
    canonical = sorted(
        [{"name": c["name"], "inferred_type": c["inferred_type"]} for c in columns],
        key=lambda x: x["name"],
    )
    return hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()


def verify_schema_fingerprint(columns: list[dict], expected_fingerprint: str) -> bool:
    """Return True if the computed schema fingerprint matches expected_fingerprint."""
    return compute_schema_fingerprint(columns) == expected_fingerprint
