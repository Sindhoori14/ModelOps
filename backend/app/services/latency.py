"""Latency percentile summary utilities."""

import numpy as np


def compute_latency_summary(latencies_ms: list[float]) -> dict[str, float]:
    if not latencies_ms:
        return {"avg_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0}
    arr = np.asarray(latencies_ms, dtype=float)
    return {
        "avg_ms": round(float(np.mean(arr)), 3),
        "p50_ms": round(float(np.percentile(arr, 50)), 3),
        "p95_ms": round(float(np.percentile(arr, 95)), 3),
        "p99_ms": round(float(np.percentile(arr, 99)), 3),
    }


def compute_latency_distribution(latencies_ms: list[float]) -> dict[str, float | int]:
    """Return full latency distribution including min, max, and sample count."""
    summary = compute_latency_summary(latencies_ms)
    if not latencies_ms:
        return {**summary, "min_ms": 0.0, "max_ms": 0.0, "count": 0}
    arr = np.asarray(latencies_ms, dtype=float)
    return {
        **summary,
        "min_ms": round(float(np.min(arr)), 3),
        "max_ms": round(float(np.max(arr)), 3),
        "count": len(latencies_ms),
    }
