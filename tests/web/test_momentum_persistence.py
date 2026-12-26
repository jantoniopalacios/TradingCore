import json

import pytest

from scenarios.BacktestWeb.app import create_app
from scenarios.BacktestWeb.database import Usuario, db
from scenarios.BacktestWeb.routes.config_helpers import (
    _build_config_params_from_form_data, _normalize_momentum_config,
)
from scenarios.BacktestWeb.routes.main_bp import SAVEABLE_BOOLEAN_FIELDS


@pytest.fixture
def client(monkeypatch, tmp_path):
    import scenarios.BacktestWeb.app as app_module
    import scenarios.BacktestWeb.routes.main_bp as main_module

    monkeypatch.setattr(app_module, 'DB_URI', 'sqlite:///:memory:')
    monkeypatch.setattr(app_module, 'ENGINE_OPTIONS', {})
    monkeypatch.setattr(main_module, 'CONFIG_SNAPSHOT_BASE_DIR', tmp_path)
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        with app.app_context():
            db.session.add(Usuario(username='momentum-test', password='offline'))
            db.session.add(Usuario(username='other-user', password='offline'))
            db.session.commit()
            with client.session_transaction() as session:
                session['logged_in'] = True
                session['user_mode'] = 'momentum-test'
            yield client


def test_form_momentum_switches_and_roles():
    form = {'momentum_active': 'True', 'momentum_period': '21',
            'momentum_buy_cross_zero_up': 'signal', 'momentum_global_ascending': 'True'}
    cfg = _build_config_params_from_form_data(form, SAVEABLE_BOOLEAN_FIELDS)
    assert cfg['momentum_active'] == 'True'
    assert cfg['momentum_period'] == 21
    assert cfg['momentum_buy_cross_zero_up'] == 'signal'
    assert cfg['momentum_global_ascending'] == 'True'
    assert cfg['momentum_global_positive'] == 'False'
    assert cfg['momentum_sell_negative'] == 'off'
    legacy = _build_config_params_from_form_data({}, SAVEABLE_BOOLEAN_FIELDS)
    assert _normalize_momentum_config(legacy) == _normalize_momentum_config({})


def test_snapshot_save_load_and_legacy_reset(client, tmp_path):
    form = {'ema_config_version': '3', 'config_file_name': 'momentum.json',
            'symbols_content': 'AAPL', 'momentum_active': 'True',
            'momentum_period': '21', 'momentum_ema_period': '7',
            'momentum_buy_positive': 'signal', 'momentum_sell_negative': 'filter',
            'momentum_global_ascending': 'True'}
    response = client.post('/save_config_file', data=form)
    assert response.status_code == 200, response.get_json()
    name = response.get_json()['filename']
    path = tmp_path / 'momentum-test' / name
    stored = json.loads(path.read_text(encoding='utf-8'))['configuracion']
    expected = _normalize_momentum_config(stored)
    assert expected['momentum_active'] == 'True'
    assert expected['momentum_period'] == 21
    assert expected['momentum_buy_positive'] == 'signal'
    assert expected['momentum_sell_negative'] == 'filter'
    assert expected['momentum_global_ascending'] == 'True'
    user = Usuario.query.filter_by(username='momentum-test').one()
    assert _normalize_momentum_config(json.loads(user.config_actual)) == expected
    # Old snapshot with current EMA version, before Momentum existed.
    legacy = path.parent / 'legacy.json'
    legacy.write_text(json.dumps({'configuracion': {'ema_config_version': '3', '_history_indicators': 'fake'},
                                  'activos': ['AAPL']}), encoding='utf-8')
    result = client.post('/load_config_file', json={'filename': 'legacy.json'})
    assert result.status_code == 200, result.get_json()
    assert '_history_indicators' not in result.get_json()['configuracion']
    assert '_history_indicators' not in json.loads(user.config_actual)
    defaults = _normalize_momentum_config({})
    assert all(result.get_json()['configuracion'][k] == v for k, v in defaults.items())
    assert _normalize_momentum_config(json.loads(user.config_actual)) == defaults
    result = client.post('/load_config_file', json={'filename': name})
    assert result.status_code == 200, result.get_json()
    assert all(result.get_json()['configuracion'][k] == v for k, v in expected.items())
    assert _normalize_momentum_config(json.loads(user.config_actual)) == expected


def test_scheduler_preference_is_per_user_and_not_imported(client, tmp_path):
    user = Usuario.query.filter_by(username='momentum-test').one()
    other = Usuario.query.filter_by(username='other-user').one()
    form = {'ema_config_version': '3', 'action': 'save_config', 'symbols_content': 'AAPL'}
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    assert client.post('/', data=form, headers=headers).get_json()['status'] == 'success'
    assert json.loads(user.config_actual)['scheduler_activo'] == 'False'
    assert other.config_actual is None

    form.update(scheduler_activo='True', config_file_name='scheduler.json')
    response = client.post('/save_config_file', data=form)
    assert response.status_code == 200
    assert json.loads(user.config_actual)['scheduler_activo'] == 'True'
    assert json.loads(user.config_actual)['enviar_mail'] == 'False'
    path = tmp_path / 'momentum-test' / response.get_json()['filename']
    assert 'scheduler_activo' not in json.loads(path.read_text(encoding='utf-8'))['configuracion']
    # Un fichero sin preferencia conserva el valor persistido y devuelve el mismo al formulario.
    response = client.post('/load_config_file', json={'filename': path.name})
    assert response.get_json()['configuracion']['scheduler_activo'] == 'True'
    assert json.loads(user.config_actual)['scheduler_activo'] == 'True'

    form.pop('scheduler_activo')
    form['enviar_mail'] = 'True'
    assert client.post('/', data=form, headers=headers).get_json()['status'] == 'success'
    assert json.loads(user.config_actual)['scheduler_activo'] == 'False'
    assert json.loads(user.config_actual)['enviar_mail'] == 'True'
    # Incluso un fichero que contiene explícitamente True no activa al usuario.
    path.write_text(json.dumps({'configuracion': {'ema_config_version': '3',
                                                'scheduler_activo': True},
                                'activos': ['AAPL']}), encoding='utf-8')
    response = client.post('/load_config_file', json={'filename': path.name})
    assert response.get_json()['configuracion']['scheduler_activo'] == 'False'
    assert json.loads(user.config_actual)['scheduler_activo'] == 'False'
    assert other.config_actual is None
