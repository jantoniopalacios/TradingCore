"""Metadatos de ejecucion de solo lectura y persistencia sin migracion SQL.

El estado final se guarda bajo una clave reservada de params_tecnicos. No es
configuracion de estrategia ni un nuevo registro economico de operaciones.
"""
import json
from trading_engine.core.execution_model import EXECUTION_STATE_SCHEMA, EXECUTION_MODELS

EXECUTION_STATE_KEY = "_execution_state"


def stored_params(raw):
    try:
        value = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def stored_execution_state(params):
    state = params.get(EXECUTION_STATE_KEY)
    if not isinstance(state, dict) or state.get("schema_version") != EXECUTION_STATE_SCHEMA:
        return None
    if (state.get("execution_model") not in EXECUTION_MODELS or
            not isinstance(state.get("execution_model_version"), str) or not state["execution_model_version"]):
        return None
    if state.get("scope") != "simulated" or state.get("capital_scope") != "per_symbol":
        return None
    if not all(isinstance(state.get(key), list) and all(isinstance(item, dict) for item in state[key])
               for key in ("open_positions", "pending_signals")):
        return None
    if (state.get("execution_model") != params.get("execution_model") or
            state.get("execution_model_version") != params.get("execution_model_version")):
        return None
    return state


def execution_model_label(params):
    model = params.get("execution_model")
    version = params.get("execution_model_version")
    names = {"close_open": "Close/Open", "close_close": "Close/Close"}
    if not isinstance(model, str) or model not in names or not isinstance(version, str) or not version:
        return "Modelo no registrado"
    return f"{names[model]} ({version})"


def execution_export_item(result):
    params = stored_params(result.params_tecnicos)
    return {
        "result_id": result.id,
        "symbol": result.symbol,
        "execution_model": params.get("execution_model"),
        "execution_model_version": params.get("execution_model_version"),
        "execution_state": stored_execution_state(params),
    }
