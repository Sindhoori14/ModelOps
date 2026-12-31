"""Compare parameters and metrics across multiple experiments."""


def diff_parameters(experiments: list[dict]) -> dict[str, dict]:
    all_keys = sorted({k for e in experiments for k in e.get("parameters", {}).keys()})
    return {
        key: {e["id"]: e.get("parameters", {}).get(key) for e in experiments}
        for key in all_keys
    }


def diff_metrics(experiments: list[dict]) -> dict[str, dict]:
    all_keys = sorted({k for e in experiments for k in e.get("metrics", {}).keys()})
    return {
        key: {e["id"]: e.get("metrics", {}).get(key) for e in experiments}
        for key in all_keys
    }


def changed_parameters_only(experiments: list[dict]) -> dict[str, dict]:
    """Return only parameters whose values differ across the given experiments."""
    full_diff = diff_parameters(experiments)
    return {
        key: values
        for key, values in full_diff.items()
        if len(set(values.values())) > 1
    }
