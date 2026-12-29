"""Pagination utilities with bounded page sizes."""

DEFAULT_PAGE_LIMIT = 25
MAX_PAGE_LIMIT = 200


def clamp_pagination(limit: int, offset: int) -> tuple[int, int]:
    safe_limit = max(1, min(limit, MAX_PAGE_LIMIT))
    safe_offset = max(0, offset)
    return safe_limit, safe_offset
