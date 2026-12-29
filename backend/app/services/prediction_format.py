"""Standard prediction output formatting helpers."""


def format_prediction_response(deployment_id: str, version_id: str, latency_ms: float, output: dict) -> dict:
    return {
        "deployment_id": deployment_id,
        "model_version_id": version_id,
        "latency_ms": round(float(latency_ms), 3),
        **output,
    }
