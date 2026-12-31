"""Default configurable monitoring alert thresholds."""

DEFAULT_PSI_WARNING = 0.10
DEFAULT_PSI_CRITICAL = 0.25
DEFAULT_ERROR_RATE_THRESHOLD = 0.05
DEFAULT_P95_LATENCY_MS = 500.0


def evaluate_alert_rules(
    *,
    psi: float = 0.0,
    error_rate: float = 0.0,
    p95_latency_ms: float = 0.0,
) -> list[dict[str, object]]:
    """Evaluate monitoring metrics against default alert thresholds."""
    alerts: list[dict[str, object]] = []
    if psi >= DEFAULT_PSI_CRITICAL:
        alerts.append({"metric": "psi", "severity": "critical", "value": psi})
    elif psi >= DEFAULT_PSI_WARNING:
        alerts.append({"metric": "psi", "severity": "warning", "value": psi})
    if error_rate >= DEFAULT_ERROR_RATE_THRESHOLD:
        alerts.append({"metric": "error_rate", "severity": "critical", "value": error_rate})
    if p95_latency_ms >= DEFAULT_P95_LATENCY_MS:
        alerts.append({"metric": "p95_latency_ms", "severity": "warning", "value": p95_latency_ms})
    return alerts


def should_suppress_alert(last_triggered_ts: float | None, now_ts: float, cooldown_seconds: float = 300.0) -> bool:
    """Return True if an alert should be suppressed due to an active cooldown window."""
    if last_triggered_ts is None:
        return False
    return (now_ts - last_triggered_ts) < cooldown_seconds
