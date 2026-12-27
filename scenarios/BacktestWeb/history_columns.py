"""HIST-02.3: catalogo y proyeccion comun de solo lectura del historial."""

from datetime import datetime

from .history_summary import number
from .history_detail import final_positions


def _column(key, label, category, kind, source, *, unit="", decimals=2,
            signed=False, color="none", filters=(), summary_key=None):
    """Metadatos de presentacion, independientes de la configuracion del motor."""
    return dict(key=key, label=label, category=category, kind=kind, source=source,
                unit=unit, decimals=decimals, signed=signed, color=color,
                filters=filters, summary_key=summary_key, sortable=kind != "action")


HISTORY_COLUMNS = (
    _column("symbol", "SÍMBOLO", "common", "text", "result", filters=("values",)),
    _column("last_close", "CIERRE", "technical", "number", "execution_state",
            filters=("range", "values")),
    _column("momentum", "MOM", "technical", "number", "history_indicators",
            unit="%", color="direction", filters=("range", "values", "direction")),
    _column("momentum_ema", "EMA-MOM", "technical", "number", "history_indicators",
            unit="%", color="direction", filters=("range", "values", "direction")),
    _column("momentum_difference_pp", "Δ MOM (pp)", "technical", "number", "history_indicators",
            signed=True, color="value", filters=("range", "values")),
    _column("return_pct", "RENT.", "evaluation", "number", "history_metrics/sql",
            unit="%", signed=True, color="value", filters=("range", "values"), summary_key="return_pct"),
    _column("buy_hold_return_pct", "B&H", "evaluation", "number", "history_metrics",
            unit="%", signed=True, filters=("range", "values"), summary_key="buy_hold_return_pct"),
    _column("difference_pp", "Δ B&H (pp)", "evaluation", "number", "history_metrics",
            signed=True, color="value", filters=("range", "values"), summary_key="difference_pp"),
    _column("sharpe_ratio", "SHARPE", "evaluation", "number", "history_metrics/sql",
            filters=("range", "values")),
    _column("max_drawdown_pct", "MAX DD", "evaluation", "number", "history_metrics/sql",
            unit="%", color="value", filters=("range", "values")),
    _column("profit_factor", "PF", "evaluation", "number", "history_metrics/sql",
            filters=("range", "values")),
    _column("closed", "CERRADAS", "evaluation", "number", "sql",
            decimals=0, filters=("range", "values"), summary_key="closed"),
    _column("win_rate_pct", "WIN RATE", "evaluation", "number", "history_metrics/sql",
            unit="%", filters=("range", "values"), summary_key="win_rate_pct"),
    _column("last_change", "ÚLTIMO CAMBIO", "operational", "date", "journal",
            filters=("range", "values")),
    _column("position", "ESTADO", "operational", "text", "execution_state/journal",
            filters=("values",)),
    _column("stop_loss", "STOP LOSS", "operational", "number", "execution_state",
            filters=("range", "values")),
    _column("stop_distance", "DIST. SL", "operational", "number", "execution_state",
            unit="%", filters=("range", "values")),
    _column("graph", "GRÁFICO", "common", "action", "result"),
)
HISTORY_COLUMN_BY_KEY = {column["key"]: column for column in HISTORY_COLUMNS}

# Las vistas solo seleccionan y ordenan claves: no generan nuevos resultados.
HISTORY_VIEWS = {
    "tracking": {
        "label": "Seguimiento de activos",
        "columns": (
            "symbol", "last_close", "momentum", "momentum_ema", "momentum_difference_pp",
            "return_pct", "last_change", "position", "stop_loss", "stop_distance", "graph",
        ),
    },
    "evaluation": {
        "label": "Evaluación de estrategias",
        "columns": (
            "symbol", "return_pct", "buy_hold_return_pct", "difference_pp", "sharpe_ratio",
            "max_drawdown_pct", "profit_factor", "closed", "win_rate_pct", "last_change",
            "position", "stop_loss", "graph",
        ),
    },
}
DEFAULT_HISTORY_VIEW = "tracking"


def _date(value):
    """Conservar fecha original acreditable; no inferir fechas de operaciones."""
    if value is None or value == "-":
        return None
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if not isinstance(value, str) or not value:
        return None
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return None
    return value


def _direction(change):
    if change is None:
        return None
    if change > 0:
        return "up"
    if change < 0:
        return "down"
    return "flat"


def _common_position_value(positions, key):
    """No inventar un SL representativo si hay varias protecciones diferentes."""
    values = [position[key] for position in positions]
    if not values or values[0] is None or any(value != values[0] for value in values):
        return None
    return values[0]


def project_history_row(summary, execution_state, *, symbol, last_change=None, legacy_position=None):
    """Proyectar una sola fila por activo a partir de datos ya recuperados de SQL.

    values contiene valores brutos comparables; los detalles de presentacion
    (direcciones, posiciones individuales y senales pendientes) van aparte.
    No descarga, recalcula indicadores, modifica registros ni agrega economia.
    """
    values = {key: None for key in HISTORY_COLUMN_BY_KEY}
    values["symbol"] = symbol
    values["last_change"] = _date(last_change)
    for key in ("return_pct", "buy_hold_return_pct", "difference_pp", "sharpe_ratio",
                "max_drawdown_pct", "profit_factor", "closed", "win_rate_pct"):
        values[key] = summary.get(key)

    indicators = summary.get("history_indicators") or {}
    for key in ("momentum", "momentum_ema", "momentum_difference_pp"):
        values[key] = number(indicators.get(key))
    changes = {
        "momentum": number(indicators.get("momentum_change_pp")),
        "momentum_ema": number(indicators.get("momentum_ema_change_pp")),
    }

    state = execution_state
    positions = []
    pending = []
    if state is not None:
        values["last_close"] = number(state.get("last_close"))
        positions = [
            {key: position[key] for key in ("tag", "size", "stop", "stop_distance")}
            for position in final_positions(state)
        ]
        values["position"] = "Dentro" if positions else "Fuera"
        values["stop_loss"] = _common_position_value(positions, "stop")
        values["stop_distance"] = _common_position_value(positions, "stop_distance")
        pending = [
            signal["Tipo"] for signal in state.get("pending_signals", [])
            if isinstance(signal.get("Tipo"), str)
        ]
    elif legacy_position in ("Dentro", "Fuera"):
        # Mantener la indicacion del ultimo evento, sin presentarla como estado acreditado.
        values["position"] = legacy_position

    return {
        "values": values,
        "as_of": _date(state.get("as_of")) if state is not None else None,
        "indicator_as_of": indicators.get("as_of"),
        "momentum_period": indicators.get("momentum_period"),
        "momentum_ema_period": indicators.get("momentum_ema_period"),
        "changes": changes,
        "directions": {key: _direction(value) for key, value in changes.items()},
        "positions": positions,
        "pending_signals": pending,
        "position_accredited": state is not None,
        "metrics_accredited": bool(summary.get("accredited")),
    }
