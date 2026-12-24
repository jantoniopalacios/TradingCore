"""Exclusión real entre procesos de prueba, sin ejecutar backtests ni SMTP."""
import importlib
import json
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from scripts.scheduler.process_lock import SchedulerLockUnavailable, scheduler_process_lock


ROOT = Path(__file__).resolve().parents[2]
CHILD = """
import sys
from pathlib import Path
from scripts.scheduler.process_lock import SchedulerLockUnavailable, scheduler_process_lock
try:
    with scheduler_process_lock(Path(sys.argv[1])):
        pass
except SchedulerLockUnavailable:
    sys.exit(2)
"""
HOLDER = """
import sys, time
from pathlib import Path
from scripts.scheduler.process_lock import scheduler_process_lock
with scheduler_process_lock(Path(sys.argv[1])):
    Path(sys.argv[2]).write_text('ready')
    time.sleep(60)
"""


def _try_child(path):
    return subprocess.run([sys.executable, '-c', CHILD, str(path)],
                          cwd=ROOT, timeout=15, capture_output=True, text=True)


def test_exclusion_entre_procesos_y_reutilizacion(tmp_path):
    path = tmp_path / 'scheduler.lock'
    with scheduler_process_lock(path):
        result = _try_child(path)
        assert result.returncode == 2, result.stderr
    # El archivo permanece, pero el siguiente proceso adquiere el bloqueo.
    assert path.exists()
    result = _try_child(path)
    assert result.returncode == 0, result.stderr


def test_liberacion_al_terminar_proceso(tmp_path):
    path, ready = tmp_path / 'scheduler.lock', tmp_path / 'ready'
    process = subprocess.Popen([sys.executable, '-c', HOLDER, str(path), str(ready)],
                               cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 15
        while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(.05)
        assert ready.exists(), 'El proceso de prueba no obtuvo el bloqueo'
        with pytest.raises(SchedulerLockUnavailable):
            with scheduler_process_lock(path):
                pytest.fail('Dos procesos han obtenido el mismo bloqueo')
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=10)
    with scheduler_process_lock(path):
        pass


def test_cli_ambos_modos_rechazan_instancia_activa(monkeypatch, tmp_path):
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    path = tmp_path / 'scheduler.lock'
    monkeypatch.setattr(scheduler, 'LOCK_FILE_PATH', path)
    calls = []
    monkeypatch.setattr(scheduler, '_setup_logging', lambda: calls.append('log'))
    monkeypatch.setattr(scheduler, '_run_with_pid', lambda immediate: calls.append(immediate))
    monkeypatch.setattr(scheduler, 'mostrar_estado_jobs', lambda: calls.append('preview'))
    @contextmanager
    def unavailable(lock_path):
        assert lock_path == path
        raise SchedulerLockUnavailable('bloqueo simulado')
        yield
    with monkeypatch.context() as unavailable_context:
        unavailable_context.setattr(scheduler, 'scheduler_process_lock', unavailable)
        assert scheduler.main([]) == 2
        assert scheduler.main(['--ahora']) == 2
        assert calls == []
        assert scheduler.main(['--estado']) == 0
    assert calls == ['preview']
    assert scheduler.main(['--ahora']) == 0
    assert scheduler.main([]) == 0
    assert calls == ['preview', 'log', True, 'log', False]


def test_preview_no_escribe_estado(monkeypatch):
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    from types import SimpleNamespace
    mock = SimpleNamespace(get_jobs=lambda: [])
    monkeypatch.setattr(scheduler, '_crear_scheduler', lambda: mock)
    calls = []
    monkeypatch.setattr(scheduler, 'registrar_jobs', lambda jobs, **kw: calls.append((jobs, kw)))
    scheduler.mostrar_estado_jobs()
    assert calls == [(mock, {'persist_status': False})]


def test_ahora_pid_estado_e_historial(monkeypatch, tmp_path):
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    pid, status = tmp_path / 'scheduler.pid', tmp_path / 'status.json'
    status.write_text(json.dumps({'scheduler': {'status': 'crashed'}, 'jobs': [{'id': 'old'}],
                                  'runs': {'other': {'status': 'ok'}}}), encoding='utf-8')
    monkeypatch.setattr(scheduler, 'PID_FILE_PATH', pid)
    monkeypatch.setattr(scheduler, 'STATUS_FILE_PATH', status)
    monkeypatch.setattr(scheduler, 'ACTIVE_SCHEDULER', None)
    monkeypatch.setattr(scheduler, 'STATUS_STATE', {'scheduler': {'started_at': None},
                                                    'jobs': [], 'runs': {}})
    def fake_run():
        assert pid.exists()
        assert json.loads(status.read_text(encoding='utf-8'))['scheduler']['status'] == 'running'
        scheduler._set_run_status('pilot', status='ok')
    monkeypatch.setattr(scheduler, 'ejecutar_todos_ahora', fake_run)
    scheduler._run_with_pid(True)
    data = json.loads(status.read_text(encoding='utf-8'))
    assert data['scheduler']['status'] == 'stopped'
    assert data['jobs'] == []
    assert set(data['runs']) == {'other', 'pilot'}
    assert not pid.exists()


def test_pid_se_limpia_si_falla_inicio(monkeypatch, tmp_path):
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    pid = tmp_path / 'scheduler.pid'
    monkeypatch.setattr(scheduler, 'PID_FILE_PATH', pid)
    monkeypatch.setattr(scheduler, 'ACTIVE_SCHEDULER', None)
    states = []
    monkeypatch.setattr(scheduler, '_set_scheduler_status', lambda state, msg: states.append(state))
    def fail():
        assert pid.exists()
        raise RuntimeError('inicio simulado fallido')
    monkeypatch.setattr(scheduler, '_run_continuo', fail)
    with pytest.raises(RuntimeError, match='inicio simulado'):
        scheduler._run_with_pid(False)
    assert states == ['crashed']
    assert not pid.exists()
