"""Categorical encoding strategy registry."""

from sklearn.preprocessing import OneHotEncoder

SUPPORTED_ENCODINGS = {"onehot", "none"}


def make_encoder(strategy: str):
    if strategy == "onehot":
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    if strategy == "none":
        return "passthrough"
    raise ValueError(f"Unsupported encoding strategy: {strategy}")
