"""HIST-01: instantanea de estadisticas nativas, no parametros de estrategia."""
import math

HISTORY_METRICS_KEY = "_history_metrics"
HISTORY_METRICS_SCHEMA = 1
# Los sufijos pct indican puntos porcentuales (no fracciones).
NATIVE_METRICS = {
    "return_pct": "Return [%]",
    "buy_hold_return_pct": "Buy & Hold Return [%]",
    "annualized_return_pct": "Return (Ann.) [%]",
    "max_drawdown_pct": "Max. Drawdown [%]",
    "sharpe_ratio": "Sharpe Ratio",
    "sortino_ratio": "Sortino Ratio",
    "calmar_ratio": "Calmar Ratio",
    "profit_factor": "Profit Factor",
    "win_rate_pct": "Win Rate [%]",
    "expectancy_pct": "Expectancy [%]",
    "best_trade_pct": "Best Trade [%]",
    "worst_trade_pct": "Worst Trade [%]",
    "avg_trade_pct": "Avg. Trade [%]",
    # Conservar la semantica de la biblioteca, no inferir exposicion de posiciones abiertas.
    "native_exposure_pct": "Exposure Time [%]",
}
DURATION_KEY = "avg_trade_duration_seconds"


def _finite_number(value):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def capture_history_metrics(stats):
    """Capturar antes del redondeo del resumen. N/D es null, nunca cero artificial."""
    metrics = {key: _finite_number(stats.get(native)) for key, native in NATIVE_METRICS.items()}
    duration = stats.get("Avg. Trade Duration")
    # Backtesting sobre fechas produce timedelta; no interpretar numeros como segundos.
    total_seconds = getattr(duration, "total_seconds", None)
    metrics[DURATION_KEY] = _finite_number(total_seconds()) if callable(total_seconds) else None
    return {"schema_version": HISTORY_METRICS_SCHEMA, "source": "backtesting.py", "metrics": metrics}


def stored_history_metrics(params):
    """Solo aceptar instantaneas completas con contrato conocido y valores JSON finitos."""
    snapshot = params.get(HISTORY_METRICS_KEY)
    if not isinstance(snapshot, dict):
        return None
    if (type(snapshot.get("schema_version")) is not int or
            snapshot["schema_version"] != HISTORY_METRICS_SCHEMA or
            snapshot.get("source") != "backtesting.py"):
        return None
    metrics = snapshot.get("metrics")
    if not isinstance(metrics, dict) or set(metrics) != set(NATIVE_METRICS) | {DURATION_KEY}:
        return None
    for value in metrics.values():
        if value is not None and (type(value) not in (int, float) or _finite_number(value) is None):
            return None
    return snapshot
