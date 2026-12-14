"""Read-only, per-export Momentum reconstruction from local OHLCV."""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from trading_engine.indicators.Filtro_Momentum import momentum_roc, momentum_ema

MOMENTUM_COLUMNS = ('Momentum', 'Momentum_EMA', 'Momentum_Diferencia',
                    'Momentum_Variacion', 'Momentum_EMA_Variacion',
                    'Momentum_Periodo', 'Momentum_EMA_Periodo',
                    'Momentum_Fecha_Referencia', 'Momentum_Origen')
_FIELDS = ('valor', 'ema', 'diferencia', 'variacion', 'ema_variacion')


def _number(value):
    try:
        value = float(value)
        return value if np.isfinite(value) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _date(value):
    if not value:
        raise ValueError('Missing date')
    value = pd.Timestamp(value)
    if pd.isna(value):
        raise ValueError('Invalid date')
    return value.tz_localize(None) if value.tzinfo else value


class MomentumExport:
    def __init__(self, path):
        self.path = Path(path)
        self.frames = {}
        self.series = {}

    def values(self, bt, trade, context):
        missing = [None] * 8 + ['NO_DISPONIBLE']
        try:
            indicators = context.get('indicadores') or {}
            original = indicators.get('Momentum') if isinstance(indicators, dict) else None
            stop = context.get('trigger') == 'stop_loss'
            if isinstance(original, dict) and original.get('fecha_referencia') and not stop:
                return [*[_number(original.get(k)) for k in _FIELDS],
                        original.get('periodo'), original.get('periodo_ema'),
                        original['fecha_referencia'], 'ORIGINAL']
            if bt is None:
                return missing
            params = json.loads(bt.params_tecnicos or '{}')
            if not isinstance(params, dict):
                return missing
            n, m = int(params.get('momentum_period', 14)), int(params.get('momentum_ema_period', 9))
            start = _date(bt.fecha_inicio_datos or params.get('start_date') or params.get('START_DATE'))
            end = _date(bt.fecha_fin_datos or params.get('end_date') or params.get('END_DATE'))
            symbol = bt.symbol
            interval = bt.intervalo or params.get('intervalo') or params.get('INTERVAL')
            if not re.fullmatch(r'[A-Za-z0-9.^=_-]+', symbol or '') or not re.fullmatch(r'[0-9]+(?:m|h|d|wk|mo)', interval or ''):
                return missing
            key = (symbol, interval)
            if key not in self.frames:
                try:
                    frame = pd.read_csv(self.path / f'{symbol}_{interval}_MAX.csv', index_col='Date', parse_dates=True)
                    frame.index = pd.DatetimeIndex(frame.index).tz_localize(None)
                    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
                        raise ValueError('Ambiguous cache')
                    self.frames[key] = pd.to_numeric(frame['Close'], errors='coerce')
                except (OSError, ValueError, KeyError, TypeError):
                    self.frames[key] = None
            close = self.frames[key]
            if close is None:
                return missing
            series_key = (*key, start, end, n, m)
            if series_key not in self.series:
                close = close.loc[start:end]
                a = momentum_roc(close, n)
                b = momentum_ema(a, m)
                self.series[series_key] = (close.index, a, b)
            index, a, b = self.series[series_key]
            # Exact signal label only when documented; otherwise strictly before
            # execution. For ambiguous weekly/monthly/intraday dates, abstain.
            signal = context.get('fecha_senal') if not stop else None
            if not signal and interval != '1d':
                return missing
            date = _date(signal or trade.fecha)
            if not signal:
                date = date.normalize()
            if date < start or date > end + pd.Timedelta(days=1):
                return missing
            i = index.searchsorted(date, side='right' if signal else 'left') - 1
            if i < 0 or (signal and index[i] != date):
                return missing
            if not np.isfinite(a[i]):
                return missing
            return [*map(_number, (a[i], b[i], a[i]-b[i],
                                    a[i]-a[i-1] if i else np.nan,
                                    b[i]-b[i-1] if i else np.nan)),
                    n, m, str(index[i]), 'RECONSTRUIDO']
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            return missing
