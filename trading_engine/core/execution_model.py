"""Contrato compartido del modelo de simulacion, sin dependencias de interfaz."""

EXECUTION_MODEL_DEFAULT = "close_open"
EXECUTION_MODEL_VERSION = "motor01_native_v1"
EXECUTION_MODELS = ("close_open", "close_close")
EXECUTION_STATE_SCHEMA = 1


def validate_execution_model(value):
    if value not in EXECUTION_MODELS:
        raise ValueError(f"Modelo de ejecucion no valido: {value!r}")
    return value
