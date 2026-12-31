"""Model version label and ordering utilities."""

from typing import Sequence


def format_version_tag(version_number: int) -> str:
    return f"v{version_number}"


def parse_version_tag(tag: str) -> int:
    """Parse a version tag like 'v3' or '3' into an integer version number."""
    cleaned = tag.strip().lower()
    if cleaned.startswith("v"):
        cleaned = cleaned[1:]
    if not cleaned.isdigit() or int(cleaned) < 1:
        raise ValueError(f"Invalid version tag: {tag!r}")
    return int(cleaned)


def next_version_number(existing_versions: Sequence[int]) -> int:
    """Return the next monotonically increasing version number."""
    return (max(existing_versions) + 1) if existing_versions else 1


def build_version_changelog(
    version_number: int,
    summary: str,
    metrics: dict[str, float] | None = None,
) -> dict[str, object]:
    """Build a structured changelog entry for a model version."""
    return {
        "tag": format_version_tag(version_number),
        "version": version_number,
        "summary": summary.strip(),
        "metrics": dict(metrics or {}),
    }

