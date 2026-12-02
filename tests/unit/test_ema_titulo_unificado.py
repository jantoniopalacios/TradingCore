"""Regresion de titulo historial para EMA unificada."""
from scenarios.BacktestWeb.routes.helpers import _build_strategy_short_title_from_params as title


def test_ema_v3_buy_activa():
    assert title({"ema_config_version": "3", "ema_v3_buy_slow_ascending": "True", "breakeven_enabled": "True", "intervalo": "1d"}) == "EMA | BE (1d)"


def test_ema_v3_sell_activa_sin_compra():
    assert title({"ema_config_version": "3", "ema_v3_sell_cross_down": "True", "intervalo": "1h"}) == "EMA (1h)"


def test_ema_v3_sin_condiciones_no_se_etiqueta_ema():
    assert title({"ema_config_version": "3", "ema_fast_period": "25", "ema_v3_buy_cross_up_role": "signal", "ema_v3_sell_spread_absolute_max_value": "5", "ema_v3_sell_slow_ascending": "False", "intervalo": "1d"}) == "BASE (1d)"


def test_ema_legacy_sigue_reconocida():
    assert title({"ema_slow_ascendente": "True", "intervalo": "1d"}) == "EMA (1d)"


def test_otros_indicadores_sin_ema():
    assert title({"rsi": "True", "macd": "True", "intervalo": "1d"}) == "RSI+MACD (1d)"


def test_ema_y_otros_indicadores():
    assert title({"ema_v3_buy_fast_above_slow": "True", "rsi": "True", "breakeven_enabled": "True", "intervalo": "1d"}) == "EMA+RSI | BE (1d)"
