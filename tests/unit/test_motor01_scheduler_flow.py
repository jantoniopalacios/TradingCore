"""Job real, configuracion real y motor real con fronteras externas sustituidas."""
import importlib
import json
from contextlib import nullcontext
from datetime import datetime
from zoneinfo import ZoneInfo
from types import SimpleNamespace

import pandas as pd
import pytest


@pytest.mark.parametrize('model', ['close_open', 'close_close'])
@pytest.mark.parametrize('mode, mail_enabled, mail_result, recipient', [
    ('scheduled', True, True, 'test@example.invalid'),
    ('scheduled', False, False, 'test@example.invalid'),
    ('scheduled', True, False, 'test@example.invalid'),
    ('report_error', True, False, 'test@example.invalid'),
    ('manual', True, True, ' manual@example.invalid '),
    ('manual', False, False, 'test@example.invalid'),
    ('manual', True, False, None),
    ('manual', True, False, '  '),
    ('manual', True, False, 'test@example.invalid'),
    ('manual_report_error', True, False, 'test@example.invalid'),
])
def test_backtest_reports_open_stop(monkeypatch, tmp_path, model, mode, mail_enabled, mail_result, recipient):
    manual = mode.startswith('manual')
    report_error = mode.endswith('report_error')
    has_recipient = bool(recipient and recipient.strip())
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    web = importlib.import_module('scenarios.BacktestWeb.Backtest')
    config = importlib.import_module('scenarios.BacktestWeb.configuracion')
    database = importlib.import_module('scenarios.BacktestWeb.database')

    class IsolatedSystem(web.System):
        pass

    # En manual manda el formulario, incluso si difiere de lo guardado antes.
    settings = dict(execution_model=model, scheduler_activo=not manual,
                    enviar_mail=True if manual else mail_enabled,
                    destinatario_email='test@example.invalid', intervalo='1d',
                    start_date='2026-01-01', end_date='2026-03-01',
                    cash=10000, commission=.002, stoploss_percentage_below_close=.05,
                    posicion_inicial_diagnostico=True, ema_config_version=3,
                    ema_fast_period=5, ema_slow_period=10,
                    ema_v3_buy_cross_up=True, ema_v3_buy_cross_up_role='signal',
                    ema_v3_sell_cross_down=True, ema_v3_sell_cross_down_role='signal',
                    filtro_fundamental=False, historial_retencion_autorizada=False)
    user = SimpleNamespace(id=1, config_actual=json.dumps(settings))
    users = SimpleNamespace(query=SimpleNamespace(filter_by=lambda **kw:
                            SimpleNamespace(first=lambda: user)))
    symbols = SimpleNamespace(query=SimpleNamespace(filter_by=lambda **kw:
                              SimpleNamespace(all=lambda: [SimpleNamespace(symbol='SYNTH', name='Synthetic')])))
    monkeypatch.setattr(database, 'Usuario', users)
    monkeypatch.setattr(scheduler, 'Usuario', users)
    monkeypatch.setattr(web, 'Usuario', users)
    monkeypatch.setattr(web, 'Simbolo', symbols)
    monkeypatch.setattr(scheduler, 'app', SimpleNamespace(app_context=nullcontext))
    monkeypatch.setattr(config, 'System', IsolatedSystem)
    monkeypatch.setattr(web, 'System', IsolatedSystem)
    monkeypatch.setattr(config, 'DATA_FILES_BASE_PATH', tmp_path / 'data')
    monkeypatch.setattr(config, 'BACKTESTING_BASE_DIR', tmp_path)
    monkeypatch.setattr(web, 'BACKTESTING_BASE_DIR', tmp_path)
    monkeypatch.setattr(web, 'migrate_legacy_valuation_cache', lambda *a, **k: None)
    monkeypatch.setattr(web, 'PREWARM_GRAPH_CACHE', False)
    monkeypatch.setattr(web, 'RETENCION_AUTOMATICA_ACTIVA', False)
    data = pd.DataFrame(dict(Symbol='SYNTH', Open=100., High=101., Low=99., Close=100., Volume=1000),
                        index=pd.date_range('2026-01-01', periods=60))
    cutoff = datetime(2026, 2, 27, 23, tzinfo=ZoneInfo('Europe/Madrid'))
    monkeypatch.setattr(scheduler, 'ultimo_cierre_diario', lambda: cutoff)
    def synthetic_download(symbols, start, end, interval, path, **kwargs):
        assert start == '2026-01-01'
        assert end == '2026-02-27'
        assert interval == '1d'
        if manual:
            assert 'daily_close_cutoff' not in kwargs
        else:
            assert kwargs['daily_close_cutoff'] == cutoff
        return data.loc[:end].copy()
    monkeypatch.setattr(web, 'descargar_datos_YF', synthetic_download)
    saved, mails, statuses = [], [], []
    monkeypatch.setattr(web, 'save_backtest_batch', lambda entries, **kw: saved.extend(entries) or [1])
    from scenarios.BacktestWeb.history_columns import project_history_row
    reads = []
    def simulated_read(user_id, ids):
        reads.append((user_id, ids))
        if report_error:
            raise ValueError('incomplete batch')
        entry, = saved
        summary = dict(entry['history_metrics']['metrics'], accredited=True,
                       history_indicators=entry['history_indicators'])
        row = project_history_row(summary, entry['execution_state'], symbol='SYNTH',
                                  last_change='2026-01-01 00:00:00')
        return [('1d', row)]
    monkeypatch.setattr(web, 'load_tracking_rows', simulated_read)
    def simulated_send(subject, body, recipient, **kwargs):
        mails.append((subject, body, recipient, kwargs))
        return mail_result
    monkeypatch.setattr(web, 'send_email', simulated_send)
    monkeypatch.setattr(scheduler, '_set_run_status', lambda username, **kw: statuses.append(kw))
    expected_mail = ('sent' if mail_result else 'error') if mail_enabled else 'not_requested'
    if manual:
        result, _, _ = web.ejecutar_backtest({
            'user_mode': 'test-user', 'user_id': 1, 'enviar_mail': mail_enabled,
            'destinatario_email': recipient, 'end_date': '2026-02-27', 'END_DATE': '2026-02-27',
        })
        assert result.attrs['mail_status'] == expected_mail
    else:
        scheduler._ejecutar_para_usuario('test-user')
        assert statuses[-1]['mail_status'] == expected_mail
        assert statuses[-1]['status'] == ('partial' if expected_mail == 'error' else 'ok'), statuses
        assert statuses[-1]['last_result_count'] == 1
        if expected_mail == 'error':
            assert 'Correo no confirmado' in statuses[-1]['last_error']
    entry, = saved
    assert entry['config_dict']['end_date'] == '2026-02-27'
    assert entry['config_dict']['END_DATE'] == '2026-02-27'
    assert IsolatedSystem.ema_buy['cross_up'] is True
    assert IsolatedSystem.ema_sell['cross_down'] is True
    for key in ('ema_v3_buy_cross_up', 'ema_v3_buy_cross_up_role',
                'ema_v3_sell_cross_down', 'ema_v3_sell_cross_down_role'):
        assert entry['config_dict'][key] == settings[key]
    assert json.loads(user.config_actual)['end_date'] == '2026-03-01'
    assert not entry.get("grafico_html")
    assert not entry.get("graph_snapshot_payload")
    assert entry['history_metrics']['schema_version'] == 1
    assert entry['history_metrics']['metrics']['buy_hold_return_pct'] == 0
    state = entry['execution_state']
    indicators = entry['history_indicators']
    assert indicators['schema_version'] == 1
    assert indicators['as_of'] == state['as_of']
    assert indicators['momentum'] == 0
    assert indicators['momentum_ema'] == 0
    assert state['execution_model'] == model
    assert state['native_stop_enabled'] is True
    assert state['closed_trades'] == 0
    position, = state['open_positions']
    assert position['stop'] == 95
    assert entry['trades_df']['Tipo'].tolist() == ['COMPRA']
    assert reads == ([(1, [1])] if mail_enabled and has_recipient else [])
    if not mail_enabled or not has_recipient or report_error:
        assert mails == []
        return
    subject, body, sent_to, options = mails[0]
    assert len(mails) == 1 and sent_to == recipient.strip()
    assert 'simulada' in subject and model in body
    assert 'Confirmar las operaciones y stops reales' in body
    assert 'Dentro' in body and 'SL 95.00' in body
    assert '0.00% →' in body
    assert 'SL 95.00' in options['html_body']
    assert 'Δ MOM (pp)' in options['html_body']


@pytest.mark.parametrize('version', [2, 3])
def test_config_roundtrip_preserves_structured_ema(monkeypatch, tmp_path, version):
    config = importlib.import_module('scenarios.BacktestWeb.configuracion')

    class IsolatedSystem:
        pass

    monkeypatch.setattr(config, 'System', IsolatedSystem)
    monkeypatch.setattr(config, 'DATA_FILES_BASE_PATH', tmp_path / 'data')
    monkeypatch.setattr(config, 'BACKTESTING_BASE_DIR', tmp_path)
    prefix = f'ema_v{version}_'
    settings = {
        'ema_config_version': str(version),
        'ema_fast_period': '5',
        'ema_slow_period': '30',
        prefix + 'buy_cross_up': 'True',
        prefix + 'sell_cross_down': True,
        prefix + 'buy_spread_signed_min': True,
        prefix + 'buy_spread_signed_min_value': '0.5',
        prefix + 'buy_lookback': '3',
        prefix + 'buy_confirmation_bars': '2',
        prefix + 'sell_minimum_change_pp': '0.25',
        prefix + 'sell_change_mode': 'per_bar',
        prefix + 'sell_fast_ascending': False,
    }
    if version == 3:
        settings[prefix + 'buy_spread_signed_min_role'] = 'filter'
        settings[prefix + 'sell_fast_ascending_role'] = 'filter'

    base = config.asignar_parametros_a_system(
        settings, {'graph_dir': tmp_path / 'graphs'}
    )
    before_buy = IsolatedSystem.ema_buy
    before_sell = IsolatedSystem.ema_sell

    config.asignar_parametros_a_system(base, base)

    assert IsolatedSystem.ema_buy == before_buy
    assert IsolatedSystem.ema_sell == before_sell
    for key, value in settings.items():
        if key.startswith(prefix):
            assert base[key] == value
