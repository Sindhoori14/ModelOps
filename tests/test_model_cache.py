"""Tests for model cache helpers."""

from app.services.model_cache import clear_model_cache, model_cache_hit_rate, model_cache_info


def test_model_cache_info_and_hit_rate():
    clear_model_cache()
    info = model_cache_info()
    assert info["currsize"] == 0
    assert model_cache_hit_rate() == 0.0
