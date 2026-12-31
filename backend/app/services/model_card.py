"""Structured Model Card generation (JSON and Markdown) for registered model versions."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


REQUIRED_PRODUCTION_METRICS = {
    "classification": ("accuracy", "f1", "roc_auc"),
    "regression": ("rmse", "mae", "r2"),
}


def _safe_markdown_cell(value: Any) -> str:
    """Escape pipe and newline characters so Markdown tables remain well-formed."""
    if value is None:
        return "N/A"
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip() or "N/A"


def _normalize_metrics(metrics: dict[str, Any] | None) -> dict[str, float | str]:
    normalized: dict[str, float | str] = {}
    if not metrics:
        return normalized
    for key in sorted(metrics):
        val = metrics[key]
        if isinstance(val, bool):
            normalized[key] = str(val)
        elif isinstance(val, (int, float)):
            normalized[key] = round(float(val), 6)
        elif val is not None:
            normalized[key] = str(val)
    return normalized


def _build_readiness_checks(
    *,
    stage: str,
    task_type: str,
    metrics: dict[str, Any],
    feature_schema: dict[str, Any],
    artifact_id: str | None,
    dataset_version_id: str | None,
    has_reference_stats: bool,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    checks.append(
        {
            "check": "artifact_linked",
            "passed": bool(artifact_id),
            "detail": "Trained model artifact is linked." if artifact_id else "Missing linked model artifact.",
        }
    )
    checks.append(
        {
            "check": "dataset_lineage_recorded",
            "passed": bool(dataset_version_id),
            "detail": (
                "Training dataset version is recorded."
                if dataset_version_id
                else "No dataset version lineage recorded."
            ),
        }
    )
    checks.append(
        {
            "check": "feature_schema_present",
            "passed": bool(feature_schema),
            "detail": (
                f"Schema defines {len(feature_schema)} feature(s)."
                if feature_schema
                else "Missing input feature schema."
            ),
        }
    )
    checks.append(
        {
            "check": "drift_baseline_present",
            "passed": has_reference_stats,
            "detail": (
                "Reference distribution statistics available for drift checks."
                if has_reference_stats
                else "No drift baseline stored; PSI/KS monitoring cannot detect shift."
            ),
        }
    )
    expected = REQUIRED_PRODUCTION_METRICS.get(task_type, ())
    present = [k for k in expected if k in metrics]
    checks.append(
        {
            "check": "core_evaluation_metrics",
            "passed": len(present) > 0,
            "detail": (
                f"Recorded core metrics: {', '.join(present)}."
                if present
                else f"No core {task_type} metrics found ({', '.join(expected)})."
            ),
        }
    )
    checks.append(
        {
            "check": "stage_assigned",
            "passed": stage in {"staging", "production"},
            "detail": f"Current lifecycle stage is '{stage}'.",
        }
    )
    return checks


def build_model_card(
    *,
    model_id: str,
    model_name: str,
    task_type: str,
    version_id: str,
    version_number: int,
    stage: str,
    status: str,
    description: str | None = None,
    notes: str | None = None,
    experiment_id: str | None = None,
    dataset_version_id: str | None = None,
    artifact_id: str | None = None,
    metrics_snapshot: dict[str, Any] | None = None,
    feature_schema: dict[str, Any] | None = None,
    reference_stats: dict[str, Any] | None = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Assemble a deterministic, audit-friendly model card dictionary."""
    clean_metrics = _normalize_metrics(metrics_snapshot)
    clean_schema = dict(feature_schema or {})
    has_ref = bool(reference_stats)

    readiness_checks = _build_readiness_checks(
        stage=stage,
        task_type=task_type,
        metrics=clean_metrics,
        feature_schema=clean_schema,
        artifact_id=artifact_id,
        dataset_version_id=dataset_version_id,
        has_reference_stats=has_ref,
    )
    passed_count = sum(1 for c in readiness_checks if c["passed"])
    ready_for_production = all(
        c["passed"]
        for c in readiness_checks
        if c["check"] != "stage_assigned"
    )

    limitations: list[str] = [
        "Offline evaluation metrics do not guarantee equivalent performance under real-world traffic.",
        "Input distribution drift (PSI/KS) does not prove concept drift without ground-truth labels.",
    ]
    if not has_ref:
        limitations.append("Drift baseline statistics are missing; monitor error rates and latency closely.")
    if not clean_schema:
        limitations.append("Input feature schema is absent; strict payload contract validation cannot be enforced.")

    features_summary = [
        {
            "name": name,
            "spec": spec if isinstance(spec, dict) else {"type": str(spec)},
        }
        for name, spec in sorted(clean_schema.items())
    ]

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "identity": {
            "model_id": model_id,
            "model_name": model_name,
            "task_type": task_type,
            "description": description or "",
            "version_id": version_id,
            "version_number": version_number,
            "stage": stage,
            "status": status,
            "notes": notes or "",
            "created_at": created_at,
        },
        "lineage": {
            "experiment_id": experiment_id,
            "dataset_version_id": dataset_version_id,
            "artifact_id": artifact_id,
        },
        "evaluation": {
            "metrics": clean_metrics,
            "metric_count": len(clean_metrics),
        },
        "input_contract": {
            "feature_count": len(features_summary),
            "features": features_summary,
        },
        "readiness": {
            "checks": readiness_checks,
            "passed_count": passed_count,
            "total_checks": len(readiness_checks),
            "ready_for_production": ready_for_production,
        },
        "limitations": limitations,
    }


def render_model_card_markdown(card: dict[str, Any]) -> str:
    """Render a model card dictionary as portable Markdown."""
    ident = card["identity"]
    lineage = card["lineage"]
    metrics = card["evaluation"]["metrics"]
    readiness = card["readiness"]

    lines = [
        f"# Model Card: {_safe_markdown_cell(ident['model_name'])} (v{ident['version_number']})",
        "",
        f"- **Task Type:** {_safe_markdown_cell(ident['task_type'])}",
        f"- **Stage:** {_safe_markdown_cell(ident['stage'])}",
        f"- **Status:** {_safe_markdown_cell(ident['status'])}",
        f"- **Production Ready:** {'Yes' if readiness['ready_for_production'] else 'No'} "
        f"({readiness['passed_count']}/{readiness['total_checks']} checks passed)",
        "",
        "## Lineage",
        "",
        f"- **Experiment ID:** `{_safe_markdown_cell(lineage['experiment_id'])}`",
        f"- **Dataset Version ID:** `{_safe_markdown_cell(lineage['dataset_version_id'])}`",
        f"- **Artifact ID:** `{_safe_markdown_cell(lineage['artifact_id'])}`",
        "",
        "## Evaluation Metrics",
        "",
    ]
    if metrics:
        lines.extend(["| Metric | Value |", "|---|---|"])
        for key, value in metrics.items():
            lines.append(f"| {_safe_markdown_cell(key)} | `{_safe_markdown_cell(value)}` |")
    else:
        lines.append("_No evaluation metrics recorded._")

    lines.extend(["", "## Readiness Checklist", "", "| Check | Passed | Detail |", "|---|---|---|"])
    for chk in readiness["checks"]:
        mark = "PASS" if chk["passed"] else "FAIL"
        lines.append(
            f"| {_safe_markdown_cell(chk['check'])} | {mark} | {_safe_markdown_cell(chk['detail'])} |"
        )

    lines.extend(["", "## Limitations & Caveats", ""])
    for item in card["limitations"]:
        lines.append(f"- {item}")

    return "\n".join(lines) + "\n"


def summarize_readiness_badge(card: dict[str, Any]) -> str:
    """Return a concise readiness badge string such as 'READY (4/4)' or 'NOT READY (2/4)'."""
    checks = card.get("readiness", {}).get("checks", [])
    total = len(checks)
    passed = sum(1 for c in checks if c.get("passed"))
    label = "READY" if total > 0 and passed == total else "NOT READY"
    return f"{label} ({passed}/{total})"
