"""Input feature schema validation for real-time prediction requests."""


def validate_prediction_features(expected_columns: list[str], payload: dict) -> list[str]:
    return [col for col in expected_columns if col not in payload]
