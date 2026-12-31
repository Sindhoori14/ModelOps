"""Safe search query normalization utilities."""


def normalize_search_query(raw: str | None, max_len: int = 100) -> str | None:
    if not raw:
        return None
    cleaned = " ".join(raw.strip().split())[:max_len]
    return cleaned or None


def matches_search_query(text: str | None, query: str | None) -> bool:
    """Return True if normalized query is empty or matches text case-insensitively."""
    norm = normalize_search_query(query)
    if not norm:
        return True
    if not text:
        return False
    return norm.lower() in text.lower()
