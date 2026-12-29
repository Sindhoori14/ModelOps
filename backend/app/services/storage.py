"""Storage abstraction for datasets and trusted ML artifacts with path-traversal protection."""

import hashlib
import re
from pathlib import Path

from app.core.config import settings
from app.core.errors import ModelOpsError


def _sanitize_segment(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", value).strip("._")
    if not cleaned:
        raise ModelOpsError("Invalid storage path segment", code="INVALID_PATH", status_code=400)
    return cleaned


class LocalStorageBackend:
    """Filesystem storage backend enforcing root-jail path safety."""

    def __init__(self, root_dir: str | None = None):
        self.root = Path(root_dir or settings.LOCAL_STORAGE_PATH).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe(self, relative_path: str) -> Path:
        target = (self.root / relative_path).resolve()
        if not str(target).startswith(str(self.root)):
            raise ModelOpsError("Path traversal attempt blocked", code="PATH_TRAVERSAL", status_code=400)
        return target

    def save_bytes(self, category: str, org_id: str, filename: str, content: bytes) -> tuple[str, str, int]:
        """Persist bytes safely. Returns (relative_storage_path, sha256_hex, size_bytes)."""
        safe_cat = _sanitize_segment(category)
        safe_org = _sanitize_segment(org_id)
        safe_name = _sanitize_segment(filename)
        rel = f"{safe_cat}/{safe_org}/{safe_name}"
        full = self._resolve_safe(rel)
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(content)
        checksum = hashlib.sha256(content).hexdigest()
        return rel, checksum, len(content)

    def read_path(self, relative_path: str) -> Path:
        target = self._resolve_safe(relative_path)
        if not target.exists():
            raise ModelOpsError("Stored file not found", code="FILE_NOT_FOUND", status_code=404)
        return target

    def delete(self, relative_path: str) -> None:
        target = self._resolve_safe(relative_path)
        if target.exists():
            target.unlink()


storage_backend = LocalStorageBackend()
