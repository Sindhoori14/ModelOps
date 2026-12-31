"""Pagination utilities with bounded page sizes."""

DEFAULT_PAGE_LIMIT = 25
MAX_PAGE_LIMIT = 200


def clamp_pagination(limit: int, offset: int) -> tuple[int, int]:
    safe_limit = max(1, min(limit, MAX_PAGE_LIMIT))
    safe_offset = max(0, offset)
    return safe_limit, safe_offset


def build_page_meta(total: int, limit: int, offset: int) -> dict[str, int | bool]:
    """Build pagination metadata including total_pages and has_more."""
    safe_limit, safe_offset = clamp_pagination(limit, offset)
    safe_total = max(0, total)
    total_pages = (safe_total + safe_limit - 1) // safe_limit if safe_total > 0 else 0
    return {
        "total": safe_total,
        "limit": safe_limit,
        "offset": safe_offset,
        "total_pages": total_pages,
        "has_more": (safe_offset + safe_limit) < safe_total,
    }
