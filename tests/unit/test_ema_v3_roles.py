"""Contrato EMA v3: ON/OFF independiente de Señal OR / Filtro AND."""
from types import SimpleNamespace
import pytest
from trading_engine.indicators import Filtro_EMA as ema


def strategy(buy=None, sell=None, fast=(1, 2, 3), slow=(2, 2, 2), version=3):
    return SimpleNamespace(
        ema_config_version=version, ema_buy=buy or {}, ema_sell=sell or {},
        ema_fast_series=list(fast), ema_slow_series=list(slow),
    )


def result(buy, fast=(1, 2, 3), slow=(2, 2, 2)):
    return ema.check_ema_buy_signal(strategy(buy=buy, fast=fast, slow=slow), False)


def test_or_either_signal_triggers():
    enabled = {'fast_ascending': True, 'slow_ascending': True}
    assert result(enabled, slow=(3, 2, 1))[0] is True
    assert result(enabled, fast=(3, 2, 1), slow=(1, 2, 3))[0] is True
    assert result(enabled, fast=(3, 2, 1), slow=(3, 2, 1)) == (False, None)


def test_on_filter_must_confirm_matching_signal():
    config = {'fast_ascending': True, 'slow_ascending': True,
              'slow_ascending_role': 'filter'}
    assert result(config, slow=(3, 2, 1)) == (False, None)
    ok, reason = result(config, slow=(1, 2, 3))
    assert ok
    assert 'fast_ascending' in reason and 'slow_ascending' in reason


def test_multiple_or_signals_and_two_filters():
    config = {'fast_ascending': True, 'slow_ascending': True,
              'slow_descending': True, 'slow_descending_role': 'signal',
              'fast_above_slow': True, 'fast_above_slow_role': 'filter',
              'spread_absolute_min': {'enabled': True, 'value': 10},
              'spread_absolute_min_role': 'filter'}
    assert result(config, fast=(3, 4, 5), slow=(3, 3, 3))[0]
    assert not result(config, fast=(3, 4, 5), slow=(8, 8, 8))[0]


def test_disabled_filter_ignored_and_role_preserved_in_configuration():
    cfg = {'fast_ascending': True, 'slow_ascending': False,
           'slow_ascending_role': 'filter'}
    assert result(cfg, slow=(3, 2, 1))[0]


def test_only_filters_does_not_create_signal():
    assert result({'fast_ascending': True, 'fast_ascending_role': 'filter'}) == (False, None)


def test_all_off_does_not_create_signal():
    assert result({'fast_ascending_role': 'signal'}) == (False, None)


def test_cross_is_punctual_even_with_filter():
    cfg = {'cross_up': True, 'fast_ascending': True, 'fast_ascending_role': 'filter'}
    assert result(cfg, fast=(1, 3), slow=(2, 2))[0]
    assert not result(cfg, fast=(1, 3, 4), slow=(2, 2, 2))[0]


def test_buy_sell_independent():
    obj = strategy(buy={'fast_ascending': True},
                   sell={'fast_descending': True}, fast=(3, 2, 1))
    assert ema.check_ema_buy_signal(obj, False) == (False, None)
    assert ema.check_ema_sell_signal(obj)[0]


def test_invalid_role_fails_closed():
    assert result({'fast_ascending': True, 'fast_ascending_role': 'unknown'}) == (False, None)


def test_legacy_v2_still_and_not_or():
    obj = strategy(buy={'fast_ascending': True, 'slow_ascending': True},
                   fast=(1, 2), slow=(2, 1), version=2)
    assert ema.check_ema_buy_signal(obj, False) == (False, None)


def test_v3_does_not_replace_other_indicators_or():
    obj = strategy(buy={'fast_ascending': True}, fast=(3, 2))
    assert ema.check_ema_buy_signal(obj, True) == (True, None)


def test_global_filter_still_applies():
    obj = strategy(buy={'fast_ascending': True})
    obj.ema_price_above_slow_pct = 0
    obj.ema_price_above_fast_pct = 0
    obj.ema_fast_above_slow_pct = 0
    assert ema.apply_ema_global_filter(obj, True) is True
