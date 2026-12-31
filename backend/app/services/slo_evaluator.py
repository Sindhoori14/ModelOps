"""Deployment Service Level Objective (SLO) evaluation and health grading."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def _percentile(sorted_vals: list[float], pct: float) -> float:
    """Linear-interpolated percentile matching numpy's default method."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return float(sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo]))


@dataclass(frozen=True)
class SLOThresholds:
    max_error_rate: float = 0.02
    critical_error_rate: float = 0.10
    max_p95_latency_ms: float = 250.0
    max_p99_latency_ms: float = 500.0
    max_psi: float = 0.25
    warning_psi: float = 0.10
    min_samples: int = 20


def evaluate_deployment_slo(
    latencies_ms: list[float],
    error_count: int,
    *,
    max_observed_psi: float | None = None,
    thresholds: SLOThresholds | None = None,
) -> dict[str, Any]:
    """Evaluate deployment health against latency, error-rate, and drift SLOs."""
    cfg = thresholds or SLOThresholds()
    total = len(latencies_ms)
    safe_errors = max(0, min(error_count, total)) if total > 0 else max(0, error_count)
    error_rate = round(safe_errors / max(total, 1), 6) if total > 0 else 0.0

    if total > 0:
        sorted_vals = sorted(float(v) for v in latencies_ms)
        avg_ms = round(sum(sorted_vals) / total, 3)
        p50_ms = round(_percentile(sorted_vals, 50), 3)
        p95_ms = round(_percentile(sorted_vals, 95), 3)
        p99_ms = round(_percentile(sorted_vals, 99), 3)
    else:
        avg_ms = p50_ms = p95_ms = p99_ms = 0.0

    metrics = {
        "sample_count": total,
        "error_count": safe_errors,
        "error_rate": error_rate,
        "avg_latency_ms": avg_ms,
        "p50_latency_ms": p50_ms,
        "p95_latency_ms": p95_ms,
        "p99_latency_ms": p99_ms,
        "max_observed_psi": round(float(max_observed_psi), 6) if max_observed_psi is not None else None,
    }

    if total < cfg.min_samples:
        return {
            "status": "insufficient_data",
            "slo_met": None,
            "metrics": metrics,
            "breaches": [],
            "warnings": [
                f"Collected {total} prediction(s); at least {cfg.min_samples} are required for reliable SLO evaluation."
            ],
            "recommendations": ["Continue collecting traffic before triggering automated rollback decisions."],
            "error_budget_remaining_pct": None,
        }

    breaches: list[dict[str, Any]] = []
    warnings: list[str] = []
    recommendations: list[str] = []
    critical = False

    if error_rate >= cfg.critical_error_rate:
        critical = True
        breaches.append(
            {
                "metric": "error_rate",
                "severity": "critical",
                "observed": error_rate,
                "threshold": cfg.critical_error_rate,
            }
        )
        recommendations.append("Investigate inference exceptions immediately and consider rollback.")
    elif error_rate > cfg.max_error_rate:
        breaches.append(
            {
                "metric": "error_rate",
                "severity": "warning",
                "observed": error_rate,
                "threshold": cfg.max_error_rate,
            }
        )
        recommendations.append("Inspect recent failed prediction logs to reduce error rate.")

    if p95_ms > cfg.max_p95_latency_ms:
        breaches.append(
            {
                "metric": "p95_latency_ms",
                "severity": "warning",
                "observed": p95_ms,
                "threshold": cfg.max_p95_latency_ms,
            }
        )
        recommendations.append("Profile slow inference calls or consider scaling deployment workers.")

    if p99_ms > cfg.max_p99_latency_ms:
        breaches.append(
            {
                "metric": "p99_latency_ms",
                "severity": "warning",
                "observed": p99_ms,
                "threshold": cfg.max_p99_latency_ms,
            }
        )
        recommendations.append("Check tail latency outliers and cold-start caching.")

    if max_observed_psi is not None:
        if max_observed_psi >= cfg.max_psi:
            critical = True
            breaches.append(
                {
                    "metric": "max_observed_psi",
                    "severity": "critical",
                    "observed": round(float(max_observed_psi), 6),
                    "threshold": cfg.max_psi,
                }
            )
            recommendations.append("Significant input drift detected; collect ground-truth labels and evaluate retraining.")
        elif max_observed_psi >= cfg.warning_psi:
            warnings.append(
                f"Moderate input drift detected (PSI={max_observed_psi:.4f} >= {cfg.warning_psi:.2f})."
            )

    if critical:
        status = "critical"
    elif breaches:
        status = "degraded"
    else:
        status = "healthy"

    if cfg.max_error_rate > 0:
        consumed = error_rate / cfg.max_error_rate
        budget_remaining = round(max(0.0, (1.0 - consumed) * 100.0), 2)
    else:
        budget_remaining = 100.0 if error_rate == 0 else 0.0

    return {
        "status": status,
        "slo_met": len(breaches) == 0,
        "metrics": metrics,
        "breaches": breaches,
        "warnings": warnings,
        "recommendations": recommendations,
        "error_budget_remaining_pct": budget_remaining,
    }


def compute_error_burn_rate(error_rate: float, max_error_rate: float = 0.02) -> dict[str, object]:
    """Compute SLO error-budget burn rate and alert severity."""
    if max_error_rate <= 0:
        burn_rate = 0.0 if error_rate == 0 else float("inf")
    else:
        burn_rate = round(max(0.0, error_rate) / max_error_rate, 3)

    if burn_rate >= 2.0:
        severity = "critical"
    elif burn_rate >= 1.0:
        severity = "elevated"
    else:
        severity = "normal"

    return {
        "burn_rate": burn_rate,
        "severity": severity,
    }
