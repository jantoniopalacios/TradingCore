"""Pruebas de causalidad de condiciones EMA v3 (sin modificar el motor).

Se evalua cada prefijo temporal como una vela nueva. Los valores EMA ya
calculados se suministran directamente para aislar la logica de senales.
"""
from types import SimpleNamespace

import pytest

from trading_engine.indicators import Filtro_EMA as ema


def evaluate(config, fast, slow, side='buy', version=3):
    obj = SimpleNamespace(
        ema_config_version=version,
        ema_buy=dict(config) if side == 'buy' else {},
        ema_sell=dict(config) if side == 'sell' else {},
        ema_fast_series=list(fast),
        ema_slow_series=list(slow),
    )
    if side == 'sell':
        return ema.check_ema_sell_signal(obj)
    return ema.check_ema_buy_signal(obj, False)


@pytest.mark.parametrize('side', ['buy', 'sell'])
@pytest.mark.parametrize('name,fast,slow,expected', [
    ('cross_up', [1, 1.5, 2.5, 3.0, 3.2], [2]*5, [False, False, True, False, False]),
    ('cross_down', [3, 2.5, 1.5, 1.0, 0.5], [2]*5, [False, False, True, False, False]),
    ('fast_minimum', [4, 3, 2, 3, 4], [2]*5, [False, False, False, True, False]),
    ('fast_maximum', [1, 2, 3, 2, 1], [2]*5, [False, False, False, True, False]),
    ('slow_minimum', [2]*5, [4, 3, 2, 3, 4], [False, False, False, True, False]),
    ('slow_maximum', [2]*5, [1, 2, 3, 2, 1], [False, False, False, True, False]),
])
def test_events_exactly_on_confirmation_bar(side, name, fast, slow, expected):
    """El evento aparece en t, nunca en t-1 ni se mantiene en t+1."""
    observed = [evaluate({name: True}, fast[:i], slow[:i], side)[0]
                for i in range(1, len(fast)+1)]
    assert observed == expected


@pytest.mark.parametrize('side', ['buy', 'sell'])
def test_same_past_different_future_same_past_results(side):
    """Cambiar velas futuras no cambia la secuencia ya evaluada en streaming."""
    fast_prefix = [3, 2, 1, 2, 3, 2, 1, 2, 3]
    slow_prefix = [2.5, 2.3, 2.1, 2.0, 2.0, 2.2, 2.4, 2.3, 2.2]
    config = {'cross_up': True, 'fast_minimum': True,
              'slow_ascending': True, 'slow_ascending_role': 'filter'}
    def history(future_fast, future_slow):
        fast = fast_prefix + future_fast
        slow = slow_prefix + future_slow
        return [evaluate(config, fast[:i], slow[:i], side)
                for i in range(1, len(fast_prefix)+1)]
    assert history([100, -100], [-100, 100]) == history([-100, 100], [100, -100])


@pytest.mark.parametrize('side', ['buy', 'sell'])
def test_or_and_both_same_candle_no_memory(side):
    """No basta con que el filtro se cumpla una vela antes o despues."""
    cfg = {'cross_up': True, 'fast_minimum': True,
           'slow_ascending': True, 'slow_ascending_role': 'filter'}
    # El cruce ocurre en t=2, pero la lenta desciende; en t=3 la lenta
    # asciende, pero no hay ni cruce ni minimo de la rapida.
    fast = [1, 1.5, 3, 3.5]
    slow = [2, 2, 2, 2.1]
    assert not evaluate(cfg, fast[:3], slow[:3], side)[0]
    assert not evaluate(cfg, fast, slow, side)[0]
    # En esta serie la rapida hace minimo en t=3 y la lenta sube en t=3.
    fast = [4, 3, 2, 3]
    slow = [1, 1.1, 1.2, 1.3]
    ok, reason = evaluate(cfg, fast, slow, side)
    assert ok and 'fast_minimum' in reason and 'slow_ascending' in reason


@pytest.mark.parametrize('side', ['buy', 'sell'])
def test_confirmation_bars_and_lookback_require_only_past(side):
    cfg = {'fast_ascending': True, 'lookback': 2, 'confirmation_bars': 2,
           'minimum_change_pp': 1, 'change_mode': 'cumulative'}
    fast = [10, 10, 11, 11, 12]
    slow = [5]*5
    assert not evaluate(cfg, fast[:4], slow[:4], side)[0]
    assert evaluate(cfg, fast, slow, side)[0]


@pytest.mark.parametrize('mode', ['cumulative', 'per_bar'])
def test_change_threshold_boundaries(mode):
    cfg = {'fast_ascending': True, 'confirmation_bars': 1,
           'minimum_change_pp': 2.0, 'change_mode': mode}
    assert evaluate(cfg, [100, 101.99], [10, 10])[0] is False
    assert evaluate(cfg, [100, 102], [10, 10])[0] is True


def test_only_filters_and_disabled_signals_fail_closed():
    cfg = {'fast_minimum': False, 'fast_minimum_role': 'signal',
           'slow_ascending': True, 'slow_ascending_role': 'filter'}
    assert evaluate(cfg, [4, 3, 2, 3], [1, 2, 3, 4]) == (False, None)


def test_bad_inputs_do_not_generate_event():
    assert evaluate({'cross_up': True}, [1, None, 3], [2, 2, 2]) == (False, None)
    assert evaluate({'fast_minimum': True}, [4, float('nan'), 3], [2, 2, 2]) == (False, None)


def test_v2_and_does_not_become_v3_or():
    cfg = {'fast_ascending': True, 'slow_ascending': True}
    assert evaluate(cfg, [1, 2], [3, 2], version=2) == (False, None)
    assert evaluate(cfg, [1, 2], [3, 2], version=3)[0] is True
