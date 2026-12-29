"""Validated trusted internal model loading service with SHA-256 verification and LRU cache."""

import hashlib
from functools import lru_cache

import joblib

from app.core.errors import ModelOpsError
from app.services.storage import storage_backend


@lru_cache(maxsize=16)
def load_verified_pipeline(storage_path: str, expected_sha256: str):
    """Load a trusted internal Scikit-learn pipeline only after SHA-256 checksum verification."""
    path = storage_backend.read_path(storage_path)
    actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_sha != expected_sha256:
        raise ModelOpsError(
            "Model artifact integrity check failed (SHA-256 mismatch)",
            code="ARTIFACT_TAMPERED",
            status_code=500,
        )
    return joblib.load(path)
