from collections import Counter
import math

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
    return bt, rows.iloc[0], trades, results.attrs.get('execution_states', {}).get(symbol)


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
