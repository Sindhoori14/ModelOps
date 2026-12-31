"""Tests for CSV formula injection sanitization."""

from app.services.csv_safety import sanitize_csv_cell, sanitize_csv_row


def test_sanitize_csv_cell():
    assert sanitize_csv_cell("=CMD()") == "'=CMD()"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell(None) == ""
    assert sanitize_csv_cell("safe") == "safe"


def test_sanitize_csv_row():
    assert sanitize_csv_row(["ok", "=SUM(A1)", 42]) == ["ok", "'=SUM(A1)", "42"]
