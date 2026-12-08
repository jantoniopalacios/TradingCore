import json
from types import SimpleNamespace
import pytest
from scenarios.BacktestWeb.execution_metadata import (
    stored_params, stored_execution_state, execution_model_label, execution_export_item,
)
from trading_engine.core.execution_model import validate_execution_model, EXECUTION_MODEL_DEFAULT


def test_legacy_history_is_not_relabelled_as_new_model():
    params = {'cash': 10000}
    result = SimpleNamespace(id=1, symbol='AAPL', params_tecnicos=json.dumps(params))
    assert execution_model_label(params) == 'Modelo no registrado'
    assert execution_export_item(result)['execution_state'] is None
    assert execution_export_item(result)['execution_model'] is None


@pytest.mark.parametrize('raw', ['[1]', 'null', 'invalid', None])
def test_invalid_historical_params_are_not_a_snapshot(raw):
    assert stored_params(raw) == {}


def test_valid_snapshot_and_mismatch():
    params = dict(execution_model='close_open', execution_model_version='motor01_native_v1')
    state = dict(params, schema_version=1, scope='simulated', capital_scope='per_symbol',
                 open_positions=[], pending_signals=[])
    params['_execution_state'] = state
    assert stored_execution_state(params) == state
    assert execution_model_label(params) == 'Close/Open (motor01_native_v1)'
    params['execution_model'] = 'close_close'
    assert stored_execution_state(params) is None


@pytest.mark.parametrize('model', [None, '', 'invalid', 1, [], {}])
def test_invalid_execution_model(model):
    with pytest.raises(ValueError, match='Modelo de ejecucion'):
        validate_execution_model(model)


def test_model_contract():
    assert EXECUTION_MODEL_DEFAULT == 'close_open'
    assert validate_execution_model('close_close') == 'close_close'
