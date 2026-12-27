from collections import Counter
import math

from trading_engine.core.history_indicators import (
    HISTORY_INDICATORS_KEY, PERIOD_KEYS, VALUE_KEYS, stored_history_indicators,
)


# Tolerancia absoluta en unidades originales (% o pp), no en valores redondeados.
INDICATOR_ABS_TOL = 1e-8
INDICATOR_LABELS = {
    'momentum': 'MOM (%)',
    'momentum_ema': 'EMA-MOM (%)',
    'momentum_change_pp': 'Variacion MOM (pp)',
    'momentum_ema_change_pp': 'Variacion EMA-MOM (pp)',
    'momentum_difference_pp': 'Diferencia MOM - EMA-MOM (pp)',
}
DIRECTION_KEYS = ('momentum_change_pp', 'momentum_ema_change_pp')

def _load_graph_market_data(
    symbol,
    start_date,
    end_date,
    intervalo,
    data_files_path,
    descargar_datos_func,
    dataframe_cls,
):
    simbolos_df = dataframe_cls([{'Symbol': symbol, 'Name': symbol}])
    stocks_data = descargar_datos_func(simbolos_df, start_date, end_date, intervalo, data_files_path)
    if stocks_data is None or stocks_data.empty:
        return None

    datos_filtrados = stocks_data[stocks_data['Symbol'] == symbol]
    if datos_filtrados.empty:
        return None

    return {symbol: datos_filtrados}


def _run_graph_backtest(
    stocks_data_dict,
    system_cls,
    config_final,
    symbol,
    run_backtest_func,
    logger,
):
    results, trades, backtest_objects = run_backtest_func(
        stocks_data_dict,
        system_cls,
        config_final,
        [symbol],
        20,
        logger,
    )
    bt = (backtest_objects or {}).get(symbol)
    if bt is None or results is None or results.empty:
        return None
    rows = results[results['Symbol'] == symbol]
    if len(rows) != 1:
        return None
    return (bt, rows.iloc[0], trades,
            results.attrs.get('execution_states', {}).get(symbol),
            results.attrs.get('history_indicators', {}).get(symbol))


def _graph_indicator_comparison(params, historical_state, regenerated, state):
    """Contrastar instantaneas acreditadas, sin recalcular ni escribir historicos.

    Diferencia numerica e imposibilidad de contraste son estados distintos.
    Los campos sin cobertura no se consideran coincidencias, ni siquiera si
    ambos son N/D. Una diferencia acreditada prevalece sobre ausencia parcial.
    """
    def unavailable(reason):
        return dict(status='unverifiable', compared=0, differences=[], unavailable=[reason])

    historical = stored_history_indicators(params)
    if historical is None:
        return unavailable('Instantanea tecnica SQL ausente o invalida.')
    recent = stored_history_indicators({HISTORY_INDICATORS_KEY: regenerated})
    if recent is None:
        return unavailable('Instantanea tecnica recalculada ausente o invalida.')

    # Proteger la misma acreditacion que usa el historial. No comparar velas
    # diferentes ni periodos distintos como si midieran la misma magnitud.
    if not isinstance(historical_state, dict) or historical.get('as_of') != historical_state.get('as_of'):
        return unavailable('Fecha de la instantanea SQL no acreditada por el estado final.')
    if not isinstance(state, dict) or recent.get('as_of') != state.get('as_of'):
        return unavailable('Fecha de la instantanea recalculada no acreditada por el estado final.')
    if any(type(params.get(key)) is not int or historical[key] != params[key] for key in PERIOD_KEYS):
        return unavailable('Periodos de la instantanea SQL no acreditados por la configuracion.')
    if historical['as_of'] != recent['as_of']:
        return unavailable(f"Velas finales diferentes: SQL={historical['as_of']}, recalculada={recent['as_of']}.")
    if any(historical[key] != recent[key] for key in PERIOD_KEYS):
        return unavailable(
            f"Periodos diferentes: SQL={historical['momentum_period']}/{historical['momentum_ema_period']}, "
            f"recalculados={recent['momentum_period']}/{recent['momentum_ema_period']}."
        )

    differences, missing = [], []
    compared = 0

    def display(value):
        return 'N/D' if value is None else str(value)

    def direction(value):
        # Misma direccion que la proyeccion historica (signo sin redondear).
        return (value > 0) - (value < 0)

    for key in VALUE_KEYS:
        old, new = historical[key], recent[key]
        label = INDICATOR_LABELS[key]
        detail = f'{label}: SQL={display(old)}, recalculado={display(new)}'
        if old is None or new is None:
            missing.append(detail)
            continue
        compared += 1
        direction_changed = key in DIRECTION_KEYS and direction(old) != direction(new)
        if direction_changed or not math.isclose(old, new, rel_tol=0, abs_tol=INDICATOR_ABS_TOL):
            differences.append(detail + (' (direccion diferente)' if direction_changed else ''))

    status = 'different' if differences else ('unverifiable' if missing else 'match')
    return dict(status=status, compared=compared, differences=differences, unavailable=missing)


def _graph_comparison(result, metrics, trades, state, historical_state):
    """Compare persisted metrics, journal rows and final state without writing SQL."""
    from ..DBStore import _clean_value, _optional_number, _trade_date, _journal_context
    import json

    differences = []
    for attr, key in (
        ('return_pct', 'Return [%]'), ('max_drawdown', 'Max. Drawdown [%]'),
        ('total_trades', 'Total Trades'), ('sharpe_ratio', 'Sharpe Ratio'),
        ('profit_factor', 'Profit Factor'), ('win_rate', 'Win Rate [%]'),
    ):
        old = getattr(result, attr, None)
        new = _clean_value(metrics.get(key))
        if old is None or key not in metrics or not math.isclose(old, new, rel_tol=0, abs_tol=0.005):
            differences.append(f'{key}: SQL={old}, recalculado={new}')

    def signature(kind, date, entry, exit_, pnl, ret, description, context):
        values = tuple(round(v, 8) if v is not None else None
                       for v in map(_optional_number, (entry, exit_, pnl, ret)))
        return (kind, date, *values, description,
                json.dumps(json.loads(context or '{}'), sort_keys=True))

    try:
        old_rows = Counter(signature(t.tipo, t.fecha, t.precio_entrada, t.precio_salida,
                                     t.pnl_absoluto, t.retorno_pct, t.descripcion, t.signal_context)
                           for t in result.trades)
        new_rows = Counter(signature(r.get('Tipo'), _trade_date(r), r.get('Precio_Entrada'),
                                     r.get('Precio_Salida'), r.get('PnL_Absoluto'), r.get('Retorno_Pct'),
                                     r.get('Descripcion', 'Estrategia'), _journal_context(r, state or {}))
                           for _, r in trades.iterrows())
        if old_rows != new_rows:
            differences.append('El diario de operaciones o actualizaciones de stop difiere.')
    except (ValueError, TypeError, AttributeError, KeyError):
        differences.append('No se pudo contrastar el diario de operaciones.')
    if historical_state is None or state is None:
        differences.append('Estado final historico o recalculado no disponible.')
    else:
        historical = dict(historical_state)
        # MOTOR-01 persisted this effective flag only in later snapshots.
        if ('native_stop_enabled' not in historical
                and historical.get('execution_model_version') == 'motor01_native_v1'
                and state.get('execution_model_version') == 'motor01_native_v1'
                and historical.get('execution_model') == state.get('execution_model')
                and historical.get('execution_model') in ('close_open', 'close_close')
                and state.get('native_stop_enabled') is True):
            historical['native_stop_enabled'] = True
        if historical != state:
            differences.append('El estado final (patrimonio, posiciones o senales) difiere.')
    return differences
