"""Las rutas antiguas de control no permiten solapamientos ni matar PID obsoletos."""
import importlib

import pytest
from flask import Flask


@pytest.fixture
def client():
    main = importlib.import_module('scenarios.BacktestWeb.routes.main_bp')
    app = Flask(__name__)
    app.secret_key = 'test'
    app.register_blueprint(main.main_bp)
    with app.test_client() as client:
        with client.session_transaction() as session:
            session['logged_in'] = True
            session['user_mode'] = 'admin'
        yield client


def test_immediate_rechazado_si_scheduler_activo(client, monkeypatch):
    main = importlib.import_module('scenarios.BacktestWeb.routes.main_bp')
    monkeypatch.setattr(main, '_is_scheduler_running_from_pid', lambda path: True)
    def fail(*args, **kwargs):
        pytest.fail('No debe lanzarse un segundo proceso')
    monkeypatch.setattr(main.subprocess, 'Popen', fail)
    response = client.post('/scheduler/start', json={'immediate': True})
    assert response.status_code == 409


@pytest.mark.parametrize('immediate', [False, True])
def test_inicio_solicita_un_unico_modo(client, monkeypatch, tmp_path, immediate):
    main = importlib.import_module('scenarios.BacktestWeb.routes.main_bp')
    monkeypatch.setattr(main, '_is_scheduler_running_from_pid', lambda path: False)
    monkeypatch.setattr(main, 'PROJECT_ROOT', tmp_path)
    monkeypatch.setattr(main, 'SCHEDULER_STATUS_PATH', tmp_path / 'status.json')
    calls = []
    monkeypatch.setattr(main.subprocess, 'Popen', lambda args, **kw: calls.append(args))
    response = client.post('/scheduler/start', json={'immediate': immediate})
    assert response.status_code == 200
    assert len(calls) == 1
    assert ('--ahora' in calls[0]) is immediate
    assert not (tmp_path / 'status.json').exists()


def test_stop_no_mata_procesos_desde_web(client, monkeypatch):
    main = importlib.import_module('scenarios.BacktestWeb.routes.main_bp')
    def fail(*args, **kwargs):
        pytest.fail('La parada operativa corresponde a Windows')
    monkeypatch.setattr(main.subprocess, 'run', fail)
    monkeypatch.setattr(main.os, 'kill', fail)
    response = client.post('/scheduler/stop')
    assert response.status_code == 409
