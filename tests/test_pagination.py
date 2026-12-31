"""Tests for pagination helpers."""

from app.services.pagination import build_page_meta, clamp_pagination


def test_clamp_pagination():
    assert clamp_pagination(500, -10) == (200, 0)
    assert clamp_pagination(0, 5) == (1, 5)


def test_build_page_meta():
    meta = build_page_meta(total=55, limit=25, offset=25)
    assert meta["total_pages"] == 3
    assert meta["has_more"] is True

    last = build_page_meta(total=55, limit=25, offset=50)
    assert last["has_more"] is False
