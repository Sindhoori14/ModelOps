"""Feature scaling transformer factory."""

from sklearn.preprocessing import MinMaxScaler, StandardScaler

SUPPORTED_SCALERS = {"standard", "minmax", "none"}


def make_scaler(strategy: str):
    if strategy == "standard":
        return StandardScaler()
    if strategy == "minmax":
        return MinMaxScaler()
    if strategy == "none":
        return "passthrough"
    raise ValueError(f"Unsupported scaling strategy: {strategy}")
