"""Prevent CSV formula injection in exported reports."""


def sanitize_csv_cell(value: object) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def sanitize_csv_row(row: list[object]) -> list[str]:
    """Sanitize every cell in a CSV row against formula injection."""
    return [sanitize_csv_cell(cell) for cell in row]
