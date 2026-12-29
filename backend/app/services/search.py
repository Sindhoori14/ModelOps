"""Safe search query normalization utilities."""


def normalize_search_query(raw: str | None, max_len: int = 100) -> str | None:
    if not raw:
        return None
    cleaned = " ".join(raw.strip().split())[:max_len]
    return cleaned or None
