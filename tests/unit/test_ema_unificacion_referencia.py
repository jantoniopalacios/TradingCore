"""Referencia antes de unificar el selector EMA: no modifica el motor ni la BD."""

import pytest
from scenarios.BacktestWeb.routes.config_helpers import _build_config_params_from_form_data
from trading_engine.indicators.Filtro_EMA import EMA_V2_BOOLEAN_CONDITIONS


EMA_FLAGS = [
    f'ema_v3_{side}_{name}'
    for side in ('buy', 'sell')
    for name in EMA_V2_BOOLEAN_CONDITIONS
]


def _base():
    return {
        'ema_config_version': '3',
        'ema_v3_buy_lookback': '2',
        'ema_v3_buy_confirmation_bars': '3',
        'ema_v3_buy_minimum_change_pp': '0.5',
        'ema_v3_buy_change_mode': 'per_bar',
        'ema_v3_sell_lookback': '4',
        'ema_v3_sell_confirmation_bars': '2',
        'ema_v3_sell_minimum_change_pp': '1.25',
        'ema_v3_sell_change_mode': 'cumulative',
        'tandas_historial_max': '10',
        'historial_retencion_autorizada': '',
    }


def _parse(fields):
    return _build_config_params_from_form_data(fields, EMA_FLAGS, include_dates=False)


def test_ema_v3_version_and_temporal_values_are_preserved():
    params = _parse(_base())
    for key, value in _base().items():
        if key == 'tandas_historial_max':
            assert params[key] == 10
        elif key == 'historial_retencion_autorizada':
            assert params[key] == 'False'
        else:
            assert params[key] == value


def test_independent_signal_filter_configuration_survives_normalization():
    form = _base()
    form.update({
        'ema_v3_buy_cross_up': 'True',
        'ema_v3_buy_cross_up_role': 'signal',
        'ema_v3_buy_fast_ascending': 'True',
        'ema_v3_buy_fast_ascending_role': 'filter',
        'ema_v3_sell_fast_descending': 'True',
        'ema_v3_sell_fast_descending_role': 'signal',
    })
    params = _parse(form)
    assert params['ema_v3_buy_cross_up'] == 'True'
    assert params['ema_v3_buy_cross_up_role'] == 'signal'
    assert params['ema_v3_buy_fast_ascending_role'] == 'filter'
    assert params['ema_v3_sell_fast_descending'] == 'True'
    assert params['ema_v3_buy_slow_ascending'] == 'False'
    assert params['ema_v3_sell_fast_ascending'] == 'False'


def test_ema_configuration_does_not_change_input_payload():
    form = _base()
    form['ema_v3_buy_cross_up'] = 'True'
    before = dict(form)
    _parse(form)
    assert form == before


@pytest.mark.parametrize('bad', ['0', '-1', '1.5', '', 'abc'])
def test_invalid_temporal_bars_fail_validation(bad):
    form = _base()
    form['ema_v3_buy_confirmation_bars'] = bad
    with pytest.raises(ValueError):
        _parse(form)


@pytest.mark.parametrize('bad', ['filterish', 'AND', 'none'])
def test_invalid_signal_role_fails_validation(bad):
    form = _base()
    form['ema_v3_sell_fast_descending_role'] = bad
    with pytest.raises(ValueError):
        _parse(form)


def test_form_save_omits_transient_keys_and_date():
    form = _base()
    form.update({'symbols_content': 'SAN.MC', 'action': 'save_config',
                 'config_file_name': 'prueba.json', 'end_date': '2026-11-30'})
    params = _parse(form)
    for field in ('symbols_content', 'action', 'config_file_name', 'end_date'):
        assert field not in params


def test_legacy_version_cannot_be_submitted_from_new_form():
    form = _base()
    form['ema_config_version'] = '2'
    with pytest.raises(ValueError, match='Solo se permite'):
        _parse(form)
