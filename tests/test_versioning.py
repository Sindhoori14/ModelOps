"""Tests for model versioning helpers."""

import pytest

from app.services.versioning import (
    build_version_changelog,
    format_version_tag,
    next_version_number,
    parse_version_tag,
)


def test_format_and_parse_version_tag():
    assert format_version_tag(3) == "v3"
    assert parse_version_tag("v3") == 3
    assert parse_version_tag(" 12 ") == 12
    with pytest.raises(ValueError):
        parse_version_tag("v0")


def test_next_version_number():
    assert next_version_number([]) == 1
    assert next_version_number([1, 2, 4]) == 5


def test_build_version_changelog():
    entry = build_version_changelog(2, "  Improved F1 score  ", {"f1": 0.91})
    assert entry["tag"] == "v2"
    assert entry["summary"] == "Improved F1 score"
    assert entry["metrics"] == {"f1": 0.91}
