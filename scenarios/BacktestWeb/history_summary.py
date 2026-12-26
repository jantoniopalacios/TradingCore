"""Proyeccion de solo lectura para el resumen compacto de HIST-01."""
import math
from trading_engine.core.history_metrics import stored_history_metrics
from trading_engine.core.history_indicators import stored_history_indicators, PERIOD_KEYS


def number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def asset_summary(result, params, execution_state):
    snapshot = stored_history_metrics(params)
    n = number(result.total_trades)
    closed = int(n) if n is not None and n >= 0 and n.is_integer() else None
    if snapshot is not None:
        metrics = snapshot['metrics']
    else:
        # Compatibilidad minima: valores originales SQL, sin reconstruccion.
        metrics = dict(return_pct=result.return_pct, sharpe_ratio=result.sharpe_ratio,
                       max_drawdown_pct=result.max_drawdown, profit_factor=result.profit_factor,
                       win_rate_pct=result.win_rate)
    values = {key: number(metrics.get(key)) for key in (
        'return_pct', 'buy_hold_return_pct', 'sharpe_ratio', 'max_drawdown_pct',
        'profit_factor', 'win_rate_pct',
    )}
    if closed == 0:
        values['win_rate_pct'] = values['profit_factor'] = None
    r, bh = values['return_pct'], values['buy_hold_return_pct']
    values['difference_pp'] = r - bh if r is not None and bh is not None else None
    values.update(accredited=snapshot is not None, closed=closed,
                  open_positions=len(execution_state['open_positions']) if execution_state is not None else None)
    indicators = stored_history_indicators(params)
    if (indicators is not None and
            (execution_state is None or indicators['as_of'] != execution_state.get('as_of')
             or any(indicators[key] != params.get(key) for key in PERIOD_KEYS))):
        indicators = None
    values['history_indicators'] = indicators
    return values


def batch_summary(assets):
    """No comparar medias con cobertura diferente ni sumar ratios de riesgo."""
    count = len(assets)

    def complete_sum(key):
        values = [asset[key] for asset in assets]
        return sum(values) if count and all(v is not None for v in values) else None

    def mean(key):
        total = complete_sum(key)
        return total / count if total is not None else None

    ret = mean('return_pct')
    bh = mean('buy_hold_return_pct')
    closed = complete_sum('closed')
    wins = [a['win_rate_pct'] * a['closed'] for a in assets
            if a['closed'] and a['win_rate_pct'] is not None]
    complete_wins = all(a['accredited'] and (a['closed'] == 0 or
                        (a['closed'] is not None and a['win_rate_pct'] is not None)) for a in assets)
    return dict(count=count, return_pct=ret, buy_hold_return_pct=bh,
                difference_pp=ret-bh if ret is not None and bh is not None else None,
                positive=sum(a['return_pct'] > 0 for a in assets) if ret is not None else None,
                closed=closed, open_positions=complete_sum('open_positions'),
                win_rate_pct=sum(wins)/closed if closed and complete_wins else None,
                benchmark_count=sum(a['buy_hold_return_pct'] is not None for a in assets),
                state_count=sum(a['open_positions'] is not None for a in assets))
