"""Integrity verification for trusted internal serialized model artifacts."""

import hashlib
from pathlib import Path


def verify_sha256(path: Path, expected_hex: str) -> bool:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest == expected_hex
