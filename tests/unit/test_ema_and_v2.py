"""Contrato inicial (RED) para señales EMA v2.

No reemplaza ni modifica las pruebas heredadas. Estos casos se esperan
fallidos hasta implementar el despacho por ema_config_version y la lógica AND.
"""
from types import SimpleNamespace

import pytest

from trading_engine.indicators import Filtro_EMA


def strategy_v2(*, buy=None, sell=None, fast=None, slow=None):
    """Solo añade los atributos que necesita el contrato de señales."""
    return SimpleNamespace(
        ema_config_version=2,
        ema_buy=buy or {},
        ema_sell=sell or {},
        ema_fast_series=fast if fast is not None else [1.0, 2.0],
        ema_slow_series=slow if slow is not None else [2.0, 1.0],
        ema_cruce_signal=False,
        ema_slow_minimo=False,
        ema_slow_ascendente=False,
        ema_slow_descendente=False,
        ema_slow_maximo=False,
        ema_slow_minimo_STATE=False,
        ema_slow_ascendente_STATE=False,
        ema_slow_descendente_STATE=False,
        ema_slow_maximo_STATE=False,
    )


def test_v2_buy_requires_all_enabled_conditions():
    strategy = strategy_v2(
        buy={"fast_ascending": True, "slow_ascending": True},
        fast=[1.0, 2.0], slow=[1.0, 0.5],
    )
    result, reason = Filtro_EMA.check_ema_buy_signal(strategy, False)
    assert result is False
    assert reason is None

    strategy.ema_slow_series = [0.5, 1.0]
    result, reason = Filtro_EMA.check_ema_buy_signal(strategy, False)
    assert result is True
    assert reason  # Debe ser trazable en los logs


def test_v2_disabled_condition_does_not_veto():
    strategy = strategy_v2(
        buy={"fast_ascending": True, "slow_ascending": False},
        fast=[1.0, 2.0], slow=[2.0, 1.0],
    )
    assert Filtro_EMA.check_ema_buy_signal(strategy, False)[0] is True


def test_v2_no_active_buy_condition_returns_no_ema_signal():
    strategy = strategy_v2(buy={})
    assert Filtro_EMA.check_ema_buy_signal(strategy, False) == (False, None)


def test_v2_cross_is_valid_only_on_current_candle():
    strategy = strategy_v2(
        buy={"cross_up": True, "fast_ascending": True},
        fast=[1.0, 3.0], slow=[2.0, 2.0],
    )
    assert Filtro_EMA.check_ema_buy_signal(strategy, False)[0] is True
    # El cruce ya ocurrió en la vela anterior: no queda pendiente.
    strategy.ema_fast_series = [1.0, 3.0, 4.0]
    strategy.ema_slow_series = [2.0, 2.0, 2.0]
    assert Filtro_EMA.check_ema_buy_signal(strategy, False)[0] is False


def test_v2_sell_independent_from_buy():
    strategy = strategy_v2(
        buy={"fast_ascending": True},
        sell={"fast_descending": True},
        fast=[3.0, 2.0], slow=[1.0, 1.0],
    )
    assert Filtro_EMA.check_ema_buy_signal(strategy, False)[0] is False
    assert Filtro_EMA.check_ema_sell_signal(strategy)[0] is True


def test_legacy_without_version_keeps_or_logic(monkeypatch):
    strategy = strategy_v2()
    del strategy.ema_config_version
    strategy.ema_cruce_signal = True
    strategy.ema_slow_ascendente = True
    strategy.ema_slow_ascendente_STATE = False
    monkeypatch.setattr(Filtro_EMA, "crossover", lambda fast, slow: True)
    assert Filtro_EMA.check_ema_buy_signal(strategy, False) == (
        True, "EMA Cruce Rápida/Lenta"
    )
