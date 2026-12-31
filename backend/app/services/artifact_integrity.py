"""Integrity verification for trusted internal serialized model artifacts."""

import hashlib
import hmac
from pathlib import Path


def compute_sha256(path: Path) -> str:
    """Compute hex SHA-256 digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_sha256(path: Path, expected_hex: str) -> bool:
    """Verify file SHA-256 digest using constant-time comparison."""
    digest = compute_sha256(path)
    return hmac.compare_digest(digest, expected_hex.lower())
