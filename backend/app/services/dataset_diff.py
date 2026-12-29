"""Compare schemas between two dataset versions."""


def diff_dataset_versions(v1_columns: list[dict], v2_columns: list[dict]) -> dict:
    m1 = {c["name"]: c["inferred_type"] for c in v1_columns}
    m2 = {c["name"]: c["inferred_type"] for c in v2_columns}
    added = sorted(set(m2) - set(m1))
    removed = sorted(set(m1) - set(m2))
    type_changed = [
        {"column": col, "from": m1[col], "to": m2[col]}
        for col in sorted(set(m1) & set(m2))
        if m1[col] != m2[col]
    ]
    return {"added_columns": added, "removed_columns": removed, "type_changes": type_changed}
