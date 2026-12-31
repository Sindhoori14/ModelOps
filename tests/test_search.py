"""Tests for search query normalization and matching."""

from app.services.search import matches_search_query, normalize_search_query


def test_normalize_and_match_search_query():
    assert normalize_search_query("  churn   model  ") == "churn model"
    assert normalize_search_query("   ") is None
    assert matches_search_query("Customer Churn Classifier", "  CHURN ") is True
    assert matches_search_query("Fraud Detector", "churn") is False
    assert matches_search_query("Any", None) is True
