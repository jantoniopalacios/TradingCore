"""HIST-02: instantanea tecnica por activo, no configuracion de estrategia."""

import math

import pandas as pd

from trading_engine.indicators.Filtro_Momentum import momentum_ema, momentum_roc

HISTORY_INDICATORS_KEY = "_history_indicators"
HISTORY_INDICATORS_SCHEMA = 1

PERIOD_KEYS = ("momentum_period", "momentum_ema_period")
VALUE_KEYS = (
    "momentum",
    "momentum_ema",
    "momentum_change_pp",
    "momentum_ema_change_pp",
    "momentum_difference_pp",
)
SNAPSHOT_KEYS = {"schema_version", "as_of", *PERIOD_KEYS, *VALUE_KEYS}


def _finite(value):
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _last(series, offset):
    return _finite(series[-offset]) if len(series) >= offset else None


def _difference(current, previous):
    if current is None or previous is None:
        return None
    return _finite(current - previous)


def capture_history_indicators(close, momentum_period, momentum_ema_period):
    """Calcular sobre la serie Close original, sin descargar datos ni alterar el motor.

    La fecha procede del indice de esa misma serie. Los periodos son los efectivos
    de la estrategia, independientemente de momentum_active. La diferencia y las
    variaciones son puntos porcentuales, sin redondeo ni busqueda de velas previas
    validas saltando huecos.
    """
    if (not isinstance(close, pd.Series) or close.empty
            or not isinstance(close.index, pd.DatetimeIndex)
            or close.index.hasnans or not close.index.is_monotonic_increasing
            or not close.index.is_unique):
        raise ValueError("Close debe contener velas fechadas, ordenadas y sin duplicados")

    mom = momentum_roc(close, momentum_period)
    ema = momentum_ema(mom, momentum_ema_period)
    current_mom, previous_mom = _last(mom, 1), _last(mom, 2)
    current_ema, previous_ema = _last(ema, 1), _last(ema, 2)

    return {
        "schema_version": HISTORY_INDICATORS_SCHEMA,
        "as_of": close.index[-1].isoformat(),
        "momentum_period": int(momentum_period),
        "momentum_ema_period": int(momentum_ema_period),
        "momentum": current_mom,
        "momentum_ema": current_ema,
        "momentum_change_pp": _difference(current_mom, previous_mom),
        "momentum_ema_change_pp": _difference(current_ema, previous_ema),
        "momentum_difference_pp": _difference(current_mom, current_ema),
    }


def stored_history_indicators(params):
    """Leer solo instantaneas completas, versionadas y con datos JSON finitos."""
    if not isinstance(params, dict):
        return None
    snapshot = params.get(HISTORY_INDICATORS_KEY)
    if not isinstance(snapshot, dict) or set(snapshot) != SNAPSHOT_KEYS:
        return None
    if (type(snapshot["schema_version"]) is not int
            or snapshot["schema_version"] != HISTORY_INDICATORS_SCHEMA):
        return None

    as_of = snapshot["as_of"]
    if not isinstance(as_of, str):
        return None
    try:
        date = pd.Timestamp(as_of)
        if pd.isna(date) or date.isoformat() != as_of:
            return None
    except (ValueError, TypeError, OverflowError):
        return None

    if any(type(snapshot[key]) is not int or snapshot[key] < 1 for key in PERIOD_KEYS):
        return None

    for key in VALUE_KEYS:
        value = snapshot[key]
        if value is not None and (type(value) not in (int, float) or _finite(value) is None):
            return None

    if snapshot["momentum_difference_pp"] != _difference(
        snapshot["momentum"], snapshot["momentum_ema"]
    ):
        return None
    if snapshot["momentum"] is None and snapshot["momentum_change_pp"] is not None:
        return None
    if snapshot["momentum_ema"] is None and snapshot["momentum_ema_change_pp"] is not None:
        return None
    return snapshot
