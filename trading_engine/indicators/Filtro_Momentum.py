"""Momentum ROC y EMA causal. Sin dependencias del motor ni persistencia."""
from numbers import Integral

import numpy as np
import pandas as pd

BUY_CONDITIONS = ('cross_zero_up', 'positive', 'ascending', 'minimum',
                  'cross_ema_up', 'above_ema', 'ema_positive', 'ema_ascending')
SELL_CONDITIONS = ('cross_zero_down', 'negative', 'descending', 'maximum',
                   'cross_ema_down', 'below_ema', 'ema_negative', 'ema_descending')
GLOBAL_CONDITIONS = ('positive', 'ascending', 'above_ema', 'ema_ascending')


def _period(value):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 1:
        raise ValueError('Momentum period must be a positive integer')
    return int(value)


def _array(values):
    result = np.asarray(values, dtype=float)
    if result.ndim != 1:
        raise ValueError('Momentum requires a one-dimensional series')
    return result


def momentum_roc(close, period=14):
    """ROC porcentual; precios no positivos/no finitos no son utilizables."""
    n = _period(period)
    prices = _array(close)
    result = np.full(len(prices), np.nan)
    if len(prices) <= n:
        return result
    current, previous = prices[n:], prices[:-n]
    valid = (np.isfinite(current) & np.isfinite(previous) &
             (current > 0) & (previous > 0))
    with np.errstate(divide='ignore', invalid='ignore', over='ignore'):
        result[n:][valid] = 100 * (current[valid] / previous[valid] - 1)
    result[~np.isfinite(result)] = np.nan
    return result


def momentum_ema(momentum, period=9):
    """EMA adjust=False, min_periods=m; reinicia tras datos no finitos.

    En tramos validos coincide con la convencion de ta.trend.ema_indicator.
    No rellena huecos ni publica una EMA antes de m valores consecutivos.
    """
    m = _period(period)
    values = _array(momentum)
    result = np.full(len(values), np.nan)
    valid = np.isfinite(values)
    edges = np.flatnonzero(np.diff(np.r_[False, valid, False]))
    for start, end in zip(edges[::2], edges[1::2]):
        result[start:end] = pd.Series(values[start:end]).ewm(
            span=m, adjust=False, min_periods=m).mean().to_numpy()
    return result


def momentum_conditions(momentum, ema):
    """Estados de la ultima vela disponible; sin memoria de cruces."""
    a, b = _array(momentum), _array(ema)
    if len(a) != len(b):
        raise ValueError('Momentum and EMA must be aligned')
    def last(series, offset):
        return series[-offset] if len(series) >= offset else np.nan
    x, p, q = (last(a, i) for i in (1, 2, 3))
    y, r = (last(b, i) for i in (1, 2))
    def check(values, condition):
        return bool(np.all(np.isfinite(values)) and condition)
    return {
        'cross_zero_up': check([p,x], p <= 0 < x),
        'cross_zero_down': check([p,x], p >= 0 > x),
        'positive': check([x], x > 0), 'negative': check([x], x < 0),
        'ascending': check([p,x], x > p), 'descending': check([p,x], x < p),
        'minimum': check([q,p,x], q > p < x),
        'maximum': check([q,p,x], q < p > x),
        'cross_ema_up': check([p,r,x,y], p <= r and x > y),
        'cross_ema_down': check([p,r,x,y], p >= r and x < y),
        'above_ema': check([x,y], x > y), 'below_ema': check([x,y], x < y),
        'ema_positive': check([y], y > 0), 'ema_negative': check([y], y < 0),
        'ema_ascending': check([r,y], y > r), 'ema_descending': check([r,y], y < r),
    }


def evaluate_momentum_block(states, roles, side):
    """Devuelve (senal, condiciones de senal satisfechas); filtros AND."""
    if side not in ('buy', 'sell'):
        raise ValueError('Invalid Momentum side')
    allowed = BUY_CONDITIONS if side == 'buy' else SELL_CONDITIONS
    if any(k not in allowed or v not in ('off', 'signal', 'filter')
           for k, v in roles.items()):
        raise ValueError('Invalid Momentum condition or role')
    signals = tuple(k for k in allowed if roles.get(k) == 'signal' and states.get(k, False))
    passed = bool(signals) and all(states.get(k, False) for k in allowed if roles.get(k) == 'filter')
    return bool(passed), signals if passed else ()


def evaluate_momentum_global(states, enabled):
    """Sin filtros activos permite; un filtro sin datos no permite."""
    if any(k not in GLOBAL_CONDITIONS or type(v) is not bool for k,v in enabled.items()):
        raise ValueError('Invalid global Momentum filter')
    return all(states.get(k, False) for k in GLOBAL_CONDITIONS if enabled.get(k, False))
