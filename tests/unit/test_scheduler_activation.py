"""SCHED-02.A.1: preferencias independientes, sin iniciar Scheduler ni SMTP."""
import importlib
import json
from contextlib import nullcontext
from types import SimpleNamespace

import pandas as pd
import pytest

from scenarios.BacktestWeb.scheduler_preferences import scheduler_activo


@pytest.mark.parametrize('value', [None, {}, {'enviar_mail': True}, 'null', '[]',
                                   'malformado', {'scheduler_activo': False},
                                   {'scheduler_activo': 'False'}, {'scheduler_activo': 1},
                                   {'scheduler_activo': 'yes'}])
def test_desactivado_por_defecto(value):
    assert scheduler_activo(value) is False


@pytest.mark.parametrize('value', [{'scheduler_activo': True}, '{"scheduler_activo":"True"}'])
def test_activacion_explicita(value):
    assert scheduler_activo(value) is True


def test_seleccion_ejecucion_y_monitorizacion(monkeypatch):
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    main = importlib.import_module('scenarios.BacktestWeb.routes.main_bp')
    users = [
        SimpleNamespace(username=name, config_actual=json.dumps(cfg))
        for name, cfg in [
            ('neither', {'scheduler_activo': False, 'enviar_mail': False}),
            ('only_mail', {'scheduler_activo': False, 'enviar_mail': True,
                           'destinatario_email': 'test@example.invalid'}),
            ('only_scheduler', {'scheduler_activo': True, 'enviar_mail': False}),
            ('both', {'scheduler_activo': True, 'enviar_mail': True,
                      'destinatario_email': 'test@example.invalid'}),
            ('no_recipient', {'scheduler_activo': True, 'enviar_mail': True}),
            ('legacy', {'enviar_mail': True, 'destinatario_email': 'test@example.invalid'}),
        ]
    ]
    users.append(SimpleNamespace(username='invalid', config_actual='null'))
    fake_users = SimpleNamespace(query=SimpleNamespace(
        all=lambda: users, filter_by=lambda **kw: SimpleNamespace(
            first=lambda: next(u for u in users if u.username == kw['username']))))
    monkeypatch.setattr(scheduler, 'Usuario', fake_users)
    monkeypatch.setattr(main, 'Usuario', fake_users)
    monkeypatch.setattr(scheduler, 'app', SimpleNamespace(app_context=nullcontext))
    monkeypatch.setattr(scheduler, '_write_status_file', lambda: None)
    monkeypatch.setattr(scheduler, 'STATUS_STATE', {'scheduler': {}})
    monkeypatch.setattr(scheduler, '_set_run_status', lambda *args, **kw: None)

    calls = []
    monkeypatch.setattr(scheduler, 'ejecutar_backtest',
                        lambda config, **kwargs: (calls.append(config) or pd.DataFrame({'Symbol': ['TEST']}), [], None))
    # Construir jobs en memoria no arranca APScheduler.
    jobs = scheduler._crear_scheduler()
    scheduler.registrar_jobs(jobs)
    expected = {'backtest_only_scheduler', 'backtest_both', 'backtest_no_recipient'}
    assert {job.id for job in jobs.get_jobs()} == expected
    assert {job['id'] for job in main._build_expected_scheduler_jobs_from_db()} == expected

    scheduler.ejecutar_todos_ahora()
    assert {c['user_mode']: c['enviar_mail'] for c in calls} == {
        'only_scheduler': False, 'both': True, 'no_recipient': False,
    }
    calls.clear()
    # Revocación posterior al registro: el job ya creado tampoco debe ejecutar.
    users[2].config_actual = '{"scheduler_activo":false}'
    scheduler._ejecutar_para_usuario('only_scheduler')
    assert calls == []
    scheduler.registrar_jobs(jobs)
    assert {job.id for job in jobs.get_jobs()} == expected - {'backtest_only_scheduler'}
