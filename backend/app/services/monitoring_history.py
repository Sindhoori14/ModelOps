"""Group monitoring records by metric name for time-series charts."""


def group_history_by_metric(records: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for r in records:
        grouped.setdefault(r["metric_name"], []).append(r)
    return grouped
