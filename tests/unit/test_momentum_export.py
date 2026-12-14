import json
from types import SimpleNamespace

import pandas as pd
import pytest

from trading_engine.indicators.momentum_export import MomentumExport


def test_original_without_cache(tmp_path):
    context = {'indicadores': {'Momentum': {'valor': 2, 'ema': 1,
                'periodo': 14, 'periodo_ema': 9, 'fecha_referencia': '2025-01-01'}}}
    assert MomentumExport(tmp_path).values(None, None, context) == [2, 1, None, None, None, 14, 9, '2025-01-01', 'ORIGINAL']


def test_reconstruction_is_causal_and_cached(tmp_path):
    dates = pd.date_range('2025-01-01', periods=6)
    path = tmp_path / 'ABC_1d_MAX.csv'
    pd.DataFrame({'Date': dates, 'Close': [100, 100, 110, 121, 500, 999]}).to_csv(path, index=False)
    bt = SimpleNamespace(symbol='ABC', intervalo='1d', fecha_inicio_datos='2025-01-02',
                         fecha_fin_datos='2025-01-06', params_tecnicos=json.dumps({'momentum_period': 1, 'momentum_ema_period': 2}))
    trade = SimpleNamespace(fecha='2025-01-05')
    export = MomentumExport(tmp_path)
    row = export.values(bt, trade, {})
    assert row[:4] == pytest.approx([10, 10, 0, 0])
    assert row[4] is None
    assert row[5:] == [1, 2, '2025-01-04 00:00:00', 'RECONSTRUIDO']
    assert export.values(bt, trade, {'fecha_senal': '2025-01-04'}) == row
    assert len(export.series) == 1
    assert export.values(bt, trade, {'fecha_senal': '2025-01-01'})[-1] == 'NO_DISPONIBLE'
    assert export.values(bt, trade, {'trigger': 'stop_loss', 'fecha_senal': '2025-01-05'}) == row
    bt.intervalo = '1wk'
    assert export.values(bt, trade, {})[-1] == 'NO_DISPONIBLE'
