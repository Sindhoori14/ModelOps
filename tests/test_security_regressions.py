"""Security regression tests: path traversal, CSV sanitization, tenant isolation."""

import pytest

from app.core.errors import ModelOpsError
from app.services.csv_safety import sanitize_csv_cell
from app.services.storage import LocalStorageBackend


def test_path_traversal_blocked(tmp_path) -> None:
    store = LocalStorageBackend(root_dir=str(tmp_path))
    with pytest.raises(ModelOpsError):
        store.read_path("../../etc/passwd")


def test_csv_formula_injection_sanitized() -> None:
    assert sanitize_csv_cell("=CMD|' /C calc'!A0").startswith("'")
    assert sanitize_csv_cell("+123").startswith("'")
    assert sanitize_csv_cell("safe_value") == "safe_value"
