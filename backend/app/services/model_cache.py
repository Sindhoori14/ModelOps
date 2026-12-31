"""Cache control helpers for the trusted model loading service."""

from app.services.model_loader import load_verified_pipeline


def clear_model_cache() -> None:
    load_verified_pipeline.cache_clear()


def model_cache_info() -> dict:
    info = load_verified_pipeline.cache_info()
    return {"hits": info.hits, "misses": info.misses, "maxsize": info.maxsize, "currsize": info.currsize}


def model_cache_hit_rate() -> float:
    """Return the model cache hit rate in [0.0, 1.0]."""
    info = load_verified_pipeline.cache_info()
    total = info.hits + info.misses
    return round(info.hits / total, 4) if total > 0 else 0.0
