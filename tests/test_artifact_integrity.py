"""Tests for artifact integrity verification."""

from pathlib import Path

from app.services.artifact_integrity import compute_sha256, verify_sha256


def test_compute_and_verify_sha256(tmp_path: Path):
    artifact = tmp_path / "model.bin"
    artifact.write_bytes(b"model-weights-v1")
    digest = compute_sha256(artifact)
    assert verify_sha256(artifact, digest) is True
    assert verify_sha256(artifact, digest.upper()) is True
    assert verify_sha256(artifact, "0" * 64) is False
