"""Corte diario y caché del Scheduler; nunca conecta con proveedores reales."""
import importlib
import json
import os
from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from scenarios.BacktestWeb.scheduler_preferences import ultimo_cierre_diario
from trading_engine.utils import Data_download

MADRID = ZoneInfo('Europe/Madrid')
CUTOFF = datetime(2024, 6, 7, 20, tzinfo=MADRID)


@pytest.mark.parametrize('now, expected', [
    (datetime(2024, 6, 7, 19, 59, tzinfo=MADRID), '2024-06-06'),
    (datetime(2024, 6, 7, 20, 0, tzinfo=MADRID), '2024-06-07'),
    (datetime(2024, 6, 8, 20, 30, tzinfo=MADRID), '2024-06-07'),
    (datetime(2024, 6, 10, 9, 0, tzinfo=MADRID), '2024-06-07'),
    (datetime(2024, 6, 10, 19, 59, tzinfo=MADRID), '2024-06-07'),
    (datetime(2024, 6, 10, 20, 0, tzinfo=MADRID), '2024-06-10'),
    (datetime(2024, 12, 9, 18, 59, tzinfo=ZoneInfo('UTC')), '2024-12-06'),
    (datetime(2024, 12, 9, 19, 0, tzinfo=ZoneInfo('UTC')), '2024-12-09'),
])
def test_corte_diario(now, expected):
    cutoff = ultimo_cierre_diario(now)
    assert cutoff.date().isoformat() == expected
    assert cutoff.hour == 20 and cutoff <= now


def test_horario_diario_y_etiqueta():
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    from scenarios.BacktestWeb.routes.helpers import _scheduler_trigger_label
    trigger = scheduler._trigger_para_intervalo('1d')
    now = datetime(2024, 6, 7, 19, tzinfo=MADRID)
    assert trigger.get_next_fire_time(None, now) == CUTOFF
    assert _scheduler_trigger_label('1d') == 'cron[mon-fri 20:00 Europe/Madrid]'
    after = datetime(2024, 6, 7, 20, 1, tzinfo=MADRID)
    assert trigger.get_next_fire_time(None, after) == datetime(2024, 6, 10, 20, tzinfo=MADRID)
    assert scheduler._trigger_para_intervalo('unknown').get_next_fire_time(None, now) == CUTOFF
    assert _scheduler_trigger_label('unknown') == _scheduler_trigger_label('1d')
    assert scheduler._trigger_para_intervalo('1wk').get_next_fire_time(None, now) == datetime(2024, 6, 10, 9, tzinfo=MADRID)
    assert scheduler._trigger_para_intervalo('1mo').get_next_fire_time(None, now) == datetime(2024, 7, 1, 9, tzinfo=MADRID)
    assert _scheduler_trigger_label('1wk') == 'cron[mon 09:00 Europe/Madrid]'
    assert _scheduler_trigger_label('1mo') == 'cron[day=1 09:00 Europe/Madrid]'


def _frame(end='2024-06-07', symbol='TEST'):
    return pd.DataFrame(
        {'Symbol': symbol, 'Open': 10., 'High': 12., 'Low': 9.,
         'Close': 10.5, 'Volume': 1000},
        index=pd.date_range('2024-04-01', end, freq='B', name='Date'),
    )


def _cache(tmp_path, symbol='TEST', end='2024-06-07', before=True):
    path = tmp_path / f'{symbol}_1d_MAX.csv'
    _frame(end, symbol).to_csv(path)
    stamp = CUTOFF.timestamp() + (-3600 if before else 60)
    os.utime(path, (stamp, stamp))
    return path


def _download(tmp_path, symbols=('TEST',)):
    return Data_download.descargar_datos_YF(
        pd.DataFrame({'Symbol': list(symbols)}),
        '2024-04-01', '2024-06-07', '1d', tmp_path,
        daily_close_cutoff=CUTOFF,
    )


def test_actualiza_misma_fecha_y_reutiliza_cierre(tmp_path, monkeypatch):
    path = _cache(tmp_path)
    updated = _frame()
    updated.loc[updated.index[-1], 'Close'] = 11.5
    calls = []
    def fetch(symbol, **kwargs):
        calls.append(symbol)
        return updated.drop(columns='Symbol')
    monkeypatch.setattr(Data_download.yf, 'download', fetch)
    result = _download(tmp_path)
    assert result.iloc[-1]['Close'] == 11.5
    assert pd.read_csv(path).iloc[-1]['Close'] == 11.5
    assert result.attrs['download_diagnostics'][0]['range_end'] == '2024-06-07'
    assert _download(tmp_path).iloc[-1]['Close'] == 11.5
    assert calls == ['TEST']


def test_cache_posterior_sin_vela_objetivo_se_actualiza(tmp_path, monkeypatch):
    _cache(tmp_path, end='2024-06-06', before=False)
    calls = []
    def fetch(symbol, **kwargs):
        calls.append(symbol)
        return _frame().drop(columns='Symbol')
    monkeypatch.setattr(Data_download.yf, 'download', fetch)
    assert _download(tmp_path).index.max() == pd.Timestamp('2024-06-07')
    assert calls == ['TEST']


@pytest.mark.parametrize('kind', ['error', 'sin_fecha', 'invalida', 'degradada'])
def test_fallo_omite_activo_y_conserva_cache(tmp_path, monkeypatch, kind):
    path = _cache(tmp_path)
    original = path.read_bytes()
    _cache(tmp_path, symbol='OTHER', before=False)
    def fetch(symbol, **kwargs):
        assert symbol == 'TEST'
        if kind == 'error':
            raise RuntimeError('fallo simulado')
        if kind == 'sin_fecha':
            return _frame('2024-06-06').drop(columns='Symbol')
        data = _frame().drop(columns='Symbol')
        if kind == 'invalida':
            data.loc[data.index[-1], 'Close'] = float('nan')
        if kind == 'degradada':
            data = data.iloc[-5:]
        return data
    monkeypatch.setattr(Data_download.yf, 'download', fetch)
    result = _download(tmp_path, ('TEST', 'OTHER'))
    assert result['Symbol'].unique().tolist() == ['OTHER']
    assert path.read_bytes() == original
    diagnostic = result.attrs['download_diagnostics'][0]
    assert diagnostic['status'] == 'unverified_daily'
    assert diagnostic['warning']


def test_recorte_excluye_vela_posterior_al_corte(tmp_path, monkeypatch):
    path = _cache(tmp_path, end='2024-06-10', before=False)
    def fail(*args, **kwargs):
        pytest.fail('No se necesita nueva descarga de la vela objetivo')
    monkeypatch.setattr(Data_download.yf, 'download', fail)
    result = _download(tmp_path)
    assert result.index.max() == pd.Timestamp('2024-06-07')
    assert pd.read_csv(path).iloc[-1]['Date'] == '2024-06-10'


@pytest.mark.parametrize('kind, expected', [
    ('none', 'error'), ('empty', 'error'), ('partial', 'partial'), ('ok', 'ok'),
])
def test_estado_de_resultado(monkeypatch, kind, expected):
    if kind == 'none':
        result = None
    elif kind == 'empty':
        result = pd.DataFrame()
    else:
        result = pd.DataFrame({'Symbol': ['TEST']})
        result.attrs['skipped_symbols_count'] = 1 if kind == 'partial' else 0
    scheduler = importlib.import_module('scripts.scheduler.backtest_scheduler')
    user = SimpleNamespace(config_actual=json.dumps({'scheduler_activo': True, 'intervalo': '1d'}))
    monkeypatch.setattr(scheduler, 'Usuario', SimpleNamespace(query=SimpleNamespace(
        filter_by=lambda **kw: SimpleNamespace(first=lambda: user))))
    monkeypatch.setattr(scheduler, 'app', SimpleNamespace(app_context=nullcontext))
    monkeypatch.setattr(scheduler, 'ultimo_cierre_diario', lambda: CUTOFF)
    monkeypatch.setattr(scheduler, 'ejecutar_backtest', lambda *args, **kwargs: (result, None, {}))
    states = []
    monkeypatch.setattr(scheduler, '_set_run_status', lambda user, **kw: states.append(kw))
    scheduler._ejecutar_para_usuario('test')
    assert states[-1]['status'] == expected
