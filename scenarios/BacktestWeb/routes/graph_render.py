import json
import os
import tempfile

import numpy as np
import pandas as pd
from pathlib import Path

from bokeh.embed import file_html
from bokeh.layouts import column
from bokeh.models import ColumnDataSource, GlyphRenderer, HoverTool, NumeralTickFormatter, CrosshairTool
from bokeh.plotting import figure
from bokeh.resources import CDN

from .helpers import _parse_iso_datetimes


GRAPH_SNAPSHOT_PREFIX = "__GRAPH_SNAPSHOT_JSON__:"


def _extract_graph_snapshot_payload_from_db(resultado):
    raw_blob = (resultado.grafico_html or '').strip()
    if not raw_blob:
        return None
    if raw_blob.startswith(GRAPH_SNAPSHOT_PREFIX):
        raw_blob = raw_blob[len(GRAPH_SNAPSHOT_PREFIX):]
    else:
        # Si no tiene prefijo, asumimos legacy HTML y no snapshot JSON.
        return None
    try:
        payload = json.loads(raw_blob)
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _render_bokeh_html_from_snapshot(snapshot_payload, resultado):
    ohlcv = snapshot_payload.get('ohlcv') or {}
    x = _parse_iso_datetimes(ohlcv.get('index'))
    o = ohlcv.get('open') or []
    h = ohlcv.get('high') or []
    l = ohlcv.get('low') or []
    c = ohlcv.get('close') or []

    n = min(len(x), len(o), len(h), len(l), len(c))
    if n <= 0:
        return None

    x = x[:n]
    o = o[:n]
    h = h[:n]
    l = l[:n]
    c = c[:n]

    valid_diffs = []
    prev = None
    for ts in x:
        if ts is not None and prev is not None:
            valid_diffs.append(max((ts - prev).total_seconds() * 1000.0, 1.0))
        if ts is not None:
            prev = ts
    candle_width = (valid_diffs[0] if valid_diffs else 24 * 60 * 60 * 1000) * 0.7

    up_idx, down_idx = [], []
    top, bottom = [], []
    for i in range(n):
        oi = o[i]
        ci = c[i]
        if oi is None or ci is None:
            top.append(oi if oi is not None else ci)
            bottom.append(ci if oi is not None else oi)
            down_idx.append(i)
            continue
        top.append(max(oi, ci))
        bottom.append(min(oi, ci))
        if ci >= oi:
            up_idx.append(i)
        else:
            down_idx.append(i)

    p_price = figure(
        x_axis_type='datetime',
        title=f"{resultado.symbol} | Precio",
        height=360,
        tools='pan,wheel_zoom,box_zoom,reset,save',
        sizing_mode='stretch_width',
    )
    p_price.segment(x, h, x, l, color='#6b7280')

    if up_idx:
        p_price.vbar(
            x=[x[i] for i in up_idx],
            width=candle_width,
            top=[top[i] for i in up_idx],
            bottom=[bottom[i] for i in up_idx],
            fill_color='#16a34a',
            line_color='#15803d',
        )
    if down_idx:
        p_price.vbar(
            x=[x[i] for i in down_idx],
            width=candle_width,
            top=[top[i] for i in down_idx],
            bottom=[bottom[i] for i in down_idx],
            fill_color='#dc2626',
            line_color='#b91c1c',
        )

    source = ColumnDataSource(data={'x': x, 'open': o, 'high': h, 'low': l, 'close': c})
    p_price.add_tools(HoverTool(
        tooltips=[('Fecha', '@x{%F %T}'), ('Open', '@open{0.00}'), ('High', '@high{0.00}'), ('Low', '@low{0.00}'), ('Close', '@close{0.00}')],
        formatters={'@x': 'datetime'},
        mode='vline',
    ))

    trades = snapshot_payload.get('trades') or {}
    entry_x = _parse_iso_datetimes(trades.get('entry_time'))
    entry_y = trades.get('entry_price') or []
    m = min(len(entry_x), len(entry_y))
    entries = [(entry_x[i], entry_y[i]) for i in range(m) if entry_x[i] is not None and entry_y[i] is not None]
    if entries:
        p_price.scatter(x=[p[0] for p in entries], y=[p[1] for p in entries], marker='triangle', size=8, color='#2563eb')

    eq = snapshot_payload.get('equity') or {}
    eq_x = _parse_iso_datetimes(eq.get('index'))
    eq_y = eq.get('equity') or []
    k = min(len(eq_x), len(eq_y))
    eq_points = [(eq_x[i], eq_y[i]) for i in range(k) if eq_x[i] is not None and eq_y[i] is not None]

    p_equity = figure(
        x_axis_type='datetime',
        title='Equity Curve',
        height=220,
        tools='pan,wheel_zoom,box_zoom,reset,save',
        sizing_mode='stretch_width',
        x_range=p_price.x_range,
    )
    if eq_points:
        p_equity.line([p[0] for p in eq_points], [p[1] for p in eq_points], line_width=2, color='#0ea5e9')

    dd_y = eq.get('drawdown_pct') or []
    d = min(len(eq_x), len(dd_y))
    dd_points = [(eq_x[i], dd_y[i]) for i in range(d) if eq_x[i] is not None and dd_y[i] is not None]
    p_dd = figure(
        x_axis_type='datetime',
        title='Drawdown %',
        height=180,
        tools='pan,wheel_zoom,box_zoom,reset,save',
        sizing_mode='stretch_width',
        x_range=p_price.x_range,
    )
    if dd_points:
        p_dd.line([p[0] for p in dd_points], [p[1] for p in dd_points], line_width=2, color='#f97316')

    return file_html(column(p_price, p_equity, p_dd, sizing_mode='stretch_width'), CDN, f"Backtest {resultado.symbol}")


def _read_graph_html_with_cache(resultado):
    # Modo sin cache de disco: reconstruir en cada visualizacion desde snapshot en BD.
    snapshot_payload = _extract_graph_snapshot_payload_from_db(resultado)
    if snapshot_payload:
        return _render_bokeh_html_from_snapshot(snapshot_payload, resultado)

    # Fallback legacy para registros historicos antiguos con HTML persistido.
    db_html = (resultado.grafico_html or '').strip()
    if db_html and not db_html.startswith(GRAPH_SNAPSHOT_PREFIX):
        return db_html

    return None


def _native_price_panel(layout):
    for child, *_ in layout.children:
        for renderer in getattr(child, 'renderers', ()):
            if isinstance(renderer, GlyphRenderer):
                source = renderer.data_source
                if {'Open', 'High', 'Low', 'Close', 'datetime', 'index'} <= set(source.data):
                    # Volume and indicators can share this source. Require OHLC glyph.
                    if getattr(renderer.glyph, 'top', None) == 'Open' and getattr(renderer.glyph, 'bottom', None) == 'Close':
                        return child, source
    raise ValueError('No se identifica el panel OHLC nativo')


def _stop_segments(strategy, dates):
    """Project native protection history onto the unresampled candle axis.

    A half-bar boundary denotes protection becoming effective between candles;
    it is not an inferred intrabar execution time. Pending/rejected entries
    never contribute a segment. A last-bar update is not yet active.
    """
    journal = getattr(strategy, '_execution_journal', None)
    if journal is None:
        return []
    segments = []
    last = len(dates) - 1
    for trade in list(strategy.closed_trades) + list(strategy.trades):
        end = trade.exit_bar if trade.exit_bar is not None else last
        events = journal.protection_history.get(trade.tag, ())
        previous = None
        for i, event in enumerate(events):
            active = int(event['active_from_bar'])
            if active > end or active > last:
                break
            start = max(float(trade.entry_bar), active - .5)
            if i + 1 < len(events):
                next_active = int(events[i + 1]['active_from_bar'])
                finish = min(float(end), next_active - .5)
            else:
                finish = float(end)
            if finish < start:
                continue
            level = float(event['level'])
            segments.append(dict(x0=start, x1=finish, y0=level, y1=level,
                                 tag=str(trade.tag), reason=str(event['source']),
                                 calculated=str(event['event'].get('Fecha', '')),
                                 effective=str(dates[active]), level=level,
                                 first_bar=max(trade.entry_bar, active), last_bar=min(end, int(finish))))
            horizontal = segments[-1]
            if previous is not None and previous['x1'] == start:
                segments.append(dict(horizontal, x1=start, y0=previous['level']))
            previous = horizontal
    return segments


def _augment_native_layout(layout, stats):
    price, source = _native_price_panel(layout)
    equity = stats['_equity_curve']['Equity']
    dates = pd.DatetimeIndex(source.data['datetime'])
    if not dates.equals(pd.DatetimeIndex(equity.index)):
        raise ValueError('El eje nativo no coincide con las velas originales')
    bars = list(source.data['index'])
    strategy = stats['_strategy']
    closed = list(strategy.closed_trades)
    opened = list(strategy.trades)

    def markers(label, points, marker, color):
        if not points:
            return
        x, y, tag, detail = zip(*points)
        ds = ColumnDataSource(dict(x=list(x), price=list(y), tag=list(tag),
                                   detail=list(detail), datetime=[dates[i] for i in x]))
        renderer = price.scatter('x', 'price', source=ds, marker=marker,
                                 size=15, fill_color=color, line_color='white', line_width=1.5,
                                 legend_label=label, name=label)
        price.add_tools(HoverTool(renderers=[renderer], tooltips=[
            ('Fecha', '@datetime{%F %T}'), ('Precio', '@price{0,0.0000}'),
            ('Tag', '@tag'), ('Estado', '@detail')], formatters={'@datetime': 'datetime'}))

    markers('Compra', [(t.entry_bar, t.entry_price, str(t.tag),
            'Posicion simulada abierta' if t in opened else 'Posicion simulada cerrada') for t in closed + opened],
            'triangle', '#15803d')
    markers('Venta', [(t.exit_bar, t.exit_price, str(t.tag),
            'Ejecucion simulada') for t in closed], 'inverted_triangle', '#dc2626')
    price.legend.click_policy = 'hide'
    # The native auto-scale callback reads these columns, not the new glyphs.
    lows = np.array(source.data['ohlc_low'], dtype=float, copy=True)
    highs = np.array(source.data['ohlc_high'], dtype=float, copy=True)
    for trade in closed + opened:
        for bar, value in [(trade.entry_bar, trade.entry_price)] + (
                [(trade.exit_bar, trade.exit_price)] if trade in closed else []):
            lows[bar] = min(lows[bar], value)
            highs[bar] = max(highs[bar], value)
    segments = _stop_segments(strategy, dates)
    if segments:
        ds = ColumnDataSource({key: [row[key] for row in segments] for key in segments[0]})
        stop = price.segment('x0', 'y0', 'x1', 'y1', source=ds,
                             color='#dc2626', line_width=2, legend_label='Stop Loss',
                             name='Stop Loss')
        # A zero-duration stop (entry and exit in the same candle) needs a
        # visible point, but is not an additional trading signal.
        points = [row for row in segments if row['x0'] == row['x1'] and row['y0'] == row['y1']]
        if points:
            price.scatter([row['x0'] for row in points], [row['level'] for row in points],
                          color='#dc2626', size=5, legend_label='Stop Loss')
        price.add_tools(HoverTool(renderers=[stop], tooltips=[
            ('Tag', '@tag'), ('Motivo', '@reason'), ('Stop', '@level{0,0.0000}'),
            ('Calculado', '@calculated'), ('Vigente desde', '@effective')]))
        for row in segments:
            for bar in range(row['first_bar'], row['last_bar'] + 1):
                lows[bar] = min(lows[bar], row['level'])
                highs[bar] = max(highs[bar], row['level'])
    source.data.update(ohlc_low=lows, ohlc_high=highs)
    # Keep operation markers above the protection lines.
    operation_markers = [r for r in price.renderers if r.name in ('Compra', 'Venta')]
    price.renderers = [r for r in price.renderers if r not in operation_markers] + operation_markers

    from trading_engine.indicators.Filtro_Momentum import momentum_roc, momentum_ema
    n = getattr(strategy, 'momentum_period', 14)
    m = getattr(strategy, 'momentum_ema_period', 9)
    mom = momentum_roc(source.data['Close'], n)
    ema = momentum_ema(mom, m)
    panel = figure(title=f'Momentum ({n}) / EMA-MOM ({m})', height=170,
                   x_range=price.x_range, width=price.width,
                   sizing_mode=price.sizing_mode or 'stretch_width',
                   tools='', toolbar_location=None, y_axis_label='%')
    for attr in ('min_border_left', 'min_border_right', 'min_border_top',
                 'min_border_bottom', 'outline_line_color'):
        setattr(panel, attr, getattr(price, attr))
    for tool in price.tools:
        if isinstance(tool, CrosshairTool):
            panel.add_tools(tool)
    ms = ColumnDataSource(dict(index=bars, datetime=dates, mom=mom, ema=ema))
    for key, label, color in [('mom', 'Momentum', '#2563eb'), ('ema', 'EMA-MOM', '#d97706')]:
        line = panel.line('index', key, source=ms, legend_label=label, color=color, line_width=2)
        panel.add_tools(HoverTool(renderers=[line], tooltips=[('Fecha', '@datetime{%F %T}'),
            (label, '@' + key + '{0.0000}')], formatters={'@datetime': 'datetime'}))
    from bokeh.models import Span
    panel.add_layout(Span(location=0, dimension='width', line_dash='dashed'))
    panel.legend.click_policy = 'hide'
    bottom = max(layout.children, key=lambda child: child[1])[0]
    panel.xaxis.formatter = bottom.xaxis[0].formatter
    panel.xaxis.ticker = bottom.xaxis[0].ticker
    bottom.xaxis.visible = False
    layout.children = list(layout.children) + [(panel, max(c[1] for c in layout.children) + 1, 0)]

    if any(axis.axis_label == 'Equity' for child, *_ in layout.children
           for axis in getattr(child, 'yaxis', ())):
        return layout

    # The native plot suppresses Equity with no closed trades. Use its actual
    # curve, same relative scale (100% initial capital), never synthetic trades.
    eq = figure(height=120, x_range=price.x_range, y_axis_label='Equity',
                sizing_mode='stretch_width', tools='', toolbar_location=None)
    eq.min_border_left = price.min_border_left
    eq.min_border_right = price.min_border_right
    eq.min_border_top = price.min_border_top
    eq.min_border_bottom = price.min_border_bottom
    eq.outline_line_color = price.outline_line_color
    eq.xaxis.visible = False
    eq.yaxis.formatter = NumeralTickFormatter(format='0,0.[00]%')
    ds = ColumnDataSource(dict(index=bars, datetime=dates,
                               equity=equity.to_numpy() / equity.iloc[0],
                               cash_equity=equity.to_numpy()))
    line = eq.line('index', 'equity', source=ds, line_width=2, legend_label='Equity')
    eq.legend.click_policy = 'hide'
    eq.add_tools(HoverTool(renderers=[line], mode='vline',
                           tooltips=[('Fecha', '@datetime{%F %T}'),
                                     ('Equity', '@equity{0.00%}'),
                                     ('Patrimonio', '@cash_equity{0,0.00}')],
                           formatters={'@datetime': 'datetime'}))
    for tool in price.tools:
        if isinstance(tool, CrosshairTool):
            eq.add_tools(tool)
    # Same grid column as OHLC: Bokeh aligns the plotting frames, not
    # just their x_range. Preserve the native toolbar and remaining panels.
    layout.children = [(eq, 0, 0)] + [
        (child, row + 1, col, *span) for child, row, col, *span in layout.children
    ]
    return layout


def _render_native_backtest_html(bt_result, result_id):
    fd, temp_html_path = tempfile.mkstemp(prefix=f"bt_{result_id}_", suffix=".html")
    os.close(fd)
    try:
        layout = bt_result.plot(filename=temp_html_path, open_browser=False, resample=False)
        doc = layout.document
        if doc is not None:
            doc.remove_root(layout)
        if any(model.document is not None for model in layout.references()):
            raise RuntimeError('No se pudo liberar el documento grafico nativo')
        # backtesting.py 0.6.5 keeps the last run statistics on the Backtest.
        combined = _augment_native_layout(layout, bt_result._results)
        return file_html(combined, CDN, f'Backtest {result_id}')
    finally:
        Path(temp_html_path).unlink(missing_ok=True)
