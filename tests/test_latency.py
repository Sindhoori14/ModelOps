"""Tests for latency summary and distribution helpers."""

from app.services.latency import compute_latency_distribution, compute_latency_summary


def test_compute_latency_summary_empty():
    assert compute_latency_summary([]) == {"avg_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0}


def test_compute_latency_distribution():
    dist = compute_latency_distribution([10.0, 20.0, 30.0, 40.0])
    assert dist["count"] == 4
    assert dist["min_ms"] == 10.0
    assert dist["max_ms"] == 40.0
    assert dist["avg_ms"] == 25.0
