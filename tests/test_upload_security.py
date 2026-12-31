"""Tests for upload filename sanitization and extension checks."""

from app.services.upload_security import is_allowed_upload, sanitize_upload_filename


def test_sanitize_upload_filename():
    assert sanitize_upload_filename("../../etc/passwd") == "passwd"
    assert sanitize_upload_filename("   ") == "dataset.csv"


def test_is_allowed_upload():
    assert is_allowed_upload("train_data.CSV") is True
    assert is_allowed_upload("features.parquet") is True
    assert is_allowed_upload("payload.exe") is False
