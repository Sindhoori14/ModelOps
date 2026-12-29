"""Cache control helpers for the trusted model loading service."""

from app.services.model_loader import load_verified_pipeline


def clear_model_cache() -> None:
    load_verified_pipeline.cache_clear()


def model_cache_info() -> dict:
    info = load_verified_pipeline.cache_info()
    return {"hits": info.hits, "misses": info.misses, "maxsize": info.maxsize, "currsize": info.currsize}
