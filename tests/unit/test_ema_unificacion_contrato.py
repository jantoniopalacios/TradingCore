"""Pruebas del contrato del formulario EMA unico; no tocan base de datos."""
from types import SimpleNamespace
from pathlib import Path

import pytest
from scenarios.BacktestWeb.routes.config_helpers import _build_config_params_from_form_data
from scenarios.BacktestWeb.routes.main_bp import _ensure_ema_current_form, SAVEABLE_BOOLEAN_FIELDS
from trading_engine.indicators.Filtro_EMA import EMA_V2_BOOLEAN_CONDITIONS


def _base(**extra):
    return {'ema_config_version': '3', 'tandas_historial_max': '5', **extra}


def _config(form):
    return _build_config_params_from_form_data(form, SAVEABLE_BOOLEAN_FIELDS)


def test_form_version_defaults_to_current_when_not_supplied():
    assert _config({'tandas_historial_max': '5'})['ema_config_version'] == '3'


@pytest.mark.parametrize('bad', ['1', '2', '0', 'false', ''])
def test_old_or_invalid_versions_cannot_be_submitted(bad):
    with pytest.raises(ValueError):
        _config(_base(ema_config_version=bad))


def test_saving_on_off_roles_and_temporal_values():
    form = _base(ema_v3_buy_cross_up='True', ema_v3_buy_cross_up_role='signal',
                 ema_v3_buy_fast_ascending='True', ema_v3_buy_fast_ascending_role='filter',
                 ema_v3_sell_cross_down='True', ema_v3_sell_cross_down_role='signal',
                 ema_v3_sell_lookback='3', ema_v3_sell_confirmation_bars='2',
                 ema_fast_period='25', ema_slow_period='175',
                 ema_price_above_slow_pct='45', ema_fast_above_slow_pct='35')
    result = _config(form)
    for key, value in form.items():
        assert result[key] == (5 if key == 'tandas_historial_max' else value)
    assert result['ema_v3_buy_slow_minimum'] == 'False'
    assert result['ema_v3_sell_fast_ascending'] == 'False'


def test_consented_legacy_conversion_flag_is_transient():
    result = _config(_base(ema_legacy_conversion_confirmed='True'))
    assert 'ema_legacy_conversion_confirmed' not in result


def test_existing_v3_configuration_does_not_require_confirmation():
    _ensure_ema_current_form(SimpleNamespace(config_actual='{"ema_config_version":"3"}'), _base())


@pytest.mark.parametrize('legacy', ['{"ema_config_version":"2"}', '{"ema_config_version":"1"}', '{"ema_fast_period":"25"}'])
def test_existing_legacy_configuration_requires_explicit_confirmation(legacy):
    user = SimpleNamespace(config_actual=legacy)
    with pytest.raises(ValueError, match='historica'):
        _ensure_ema_current_form(user, _base())
    _ensure_ema_current_form(user, _base(ema_legacy_conversion_confirmed='True'))


def test_ema_form_has_no_version_selector_and_preserves_global_percentages():
    content = (Path(__file__).resolve().parents[2] / 'scenarios/BacktestWeb/templates/_tab_ema.html').read_text(encoding='utf-8')
    assert '<select class="form-select" name="ema_config_version"' not in content
    assert 'name="ema_config_version"' in content
    assert 'value="3"' in content
    assert 'ema-v2-panel' not in content and 'ema-legacy-panel' not in content
    assert content.count('data-ema-v3-condition>') == 36
    for name in ('ema_fast_period', 'ema_slow_period', 'ema_price_above_slow_pct', 'ema_price_above_fast_pct', 'ema_fast_above_slow_pct'):
        assert content.count('name="'+name+'"') == 1
