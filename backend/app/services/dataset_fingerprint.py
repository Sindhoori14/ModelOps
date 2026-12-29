"""Dataset schema fingerprinting for lineage and reproducibility."""

import hashlib
import json


def compute_schema_fingerprint(columns: list[dict]) -> str:
    canonical = sorted(
        [{"name": c["name"], "inferred_type": c["inferred_type"]} for c in columns],
        key=lambda x: x["name"],
    )
    return hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()
