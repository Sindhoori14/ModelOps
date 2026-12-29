"""Build unified comparison matrices across selected experiments."""

from app.services.experiment_diff import diff_metrics, diff_parameters


def build_comparison_table(experiments: list[dict]) -> dict:
    return {
        "experiment_ids": [e["id"] for e in experiments],
        "names": {e["id"]: e["name"] for e in experiments},
        "parameters": diff_parameters(experiments),
        "metrics": diff_metrics(experiments),
    }
