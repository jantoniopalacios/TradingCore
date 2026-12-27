"""FUND-01A.4 A: ayuda contextual sin alterar las descargas."""
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
import pytest

TEMPLATES = Path(__file__).resolve().parents[2] / "scenarios" / "BacktestWeb" / "templates"

from scenarios.BacktestWeb.history_columns import (
    DEFAULT_HISTORY_VIEW, HISTORY_COLUMNS, HISTORY_VIEWS, project_history_row,
)


def history_context():
    return dict(history_columns=HISTORY_COLUMNS, history_views=HISTORY_VIEWS,
                default_history_view=DEFAULT_HISTORY_VIEW)

COLUMNS = ['Activo', 'Tipo', 'Fecha', 'Entrada', 'Salida', 'PnL_Abs', 'Retorno_Pct', 'Trigger', 'Signal_Context', 'EPS_Diluido', 'LTM_EPS', 'LTM_EPS_Pct', 'PER', 'PER_M5Y', 'PER_vs_M5Y_Pct', 'MoS', 'Full_Ratio', 'Fund_Fecha_Publicacion', 'Fund_Proveedor', 'Fund_Antiguedad_Dias', 'Fund_Estado', 'Fund_Observaciones', 'Fund_Precio_Referencia', 'Fund_Fecha_Precio']

COLUMNS += ['Momentum', 'Momentum_EMA', 'Momentum_Diferencia', 'Momentum_Variacion', 'Momentum_EMA_Variacion', 'Momentum_Periodo', 'Momentum_EMA_Periodo', 'Momentum_Fecha_Referencia', 'Momentum_Origen']

@pytest.mark.parametrize("user", ["alice", "admin"])
def test_csv_help_columns_and_role(user):
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    rendered = env.get_template("_help_csv_exports.html").render(session={"user_mode": user})
    assert "35 columnas fijas" in rendered
    assert "26 columnas fijas" not in rendered
    assert rendered.count('id="csvIndividualHelpModal"') == 1
    assert ('id="csvGlobalHelpModal"' in rendered) == (user == "admin")
    assert ("destinatario_email" in rendered) == (user == "admin")
    for name in COLUMNS:
        assert rendered.count(f"<code>{name}</code>") == (2 if user == "admin" else 1)
    assert "<code>Usuario</code>" in rendered
    assert "<code>Tanda</code>" in rendered
    assert ("<code>Usuario Propietario</code>" in rendered) == (user == "admin")
    assert ("<code>ID Tanda</code>" in rendered) == (user == "admin")

@pytest.mark.parametrize("user", ["alice", "admin"])
def test_historial_help_and_download_links(user):
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    env.globals["url_for"] = lambda endpoint, **kwargs: "/" + endpoint
    record = dict(id=1, symbol="AAPL", return_pct=1, sharpe_ratio=1, max_drawdown=1,
                  win_rate=50, ultima_operacion_fecha=None, ultima_operacion_tipo=None,
                  total_trades=2, graph_available=False)
    from types import SimpleNamespace
    from scenarios.BacktestWeb.history_summary import asset_summary, batch_summary
    record['profit_factor'] = 1.5
    record['history_summary'] = asset_summary(SimpleNamespace(**record), {}, None)
    record['history_row'] = project_history_row(record['history_summary'], None,
                                                symbol=record['symbol'])
    tanda = dict(activos=[record], summary=batch_summary([record['history_summary']]), fecha="2025-06-15", titulo_estrategia="EMA",
                 usuario_nombre=user, id_tanda=7, usuario_id=2, diagnostico_lote=None)
    rendered = env.get_template("_tab_historial.html").render(
        session={"user_mode": user}, registros={7: tanda}, **history_context())
    assert 'history-assets-scroll' in rendered
    assert 'data-history-rows' in rendered
    assert 'N/D' in rendered
    assert 'target="_blank" rel="noopener"' in rendered
    assert 'href="/main.export_tanda"' in rendered
    assert 'aria-label="Ayuda CSV individual"' in rendered
    assert rendered.count('id="csvIndividualHelpModal"') == 1
    assert ('href="/main.export_todo_admin"' in rendered) == (user == "admin")
    assert ('data-bs-target="#csvGlobalHelpModal"' in rendered) == (user == "admin")



def test_history_compact_display_preserves_stop_and_intraday_time():
    from types import SimpleNamespace
    from scenarios.BacktestWeb.history_summary import asset_summary, batch_summary
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    env.globals["url_for"] = lambda endpoint, **kwargs: "/" + endpoint
    assets = []
    for id_, symbol, interval, date in [(1, 'ZZZ', '1d', '2026-12-15 00:00:00'),
                                         (2, 'AAA', '1h', '2026-12-16 00:00:00')]:
        state = {'open_positions': [{'size': 2812, 'stop': 4.1453999999999995}], 'pending_signals': []}
        r = dict(id=id_, symbol=symbol, intervalo=interval, return_pct=1, sharpe_ratio=1,
                 max_drawdown=-1, win_rate=50, total_trades=2, profit_factor=2,
                 ultima_operacion_fecha=date, ultima_operacion_tipo='Dentro',
                 execution_model_label='Close/Open (test)', execution_state=state)
        r['history_summary'] = asset_summary(SimpleNamespace(**r), {}, state)
        r['history_row'] = project_history_row(r['history_summary'], state, symbol=symbol,
                                               last_change=date, legacy_position='Dentro')
        assets.append(r)
    tanda = dict(activos=assets, summary=batch_summary([r['history_summary'] for r in assets]),
                 fecha='2026-12-22', titulo_estrategia='EMA', usuario_nombre='alice',
                 id_tanda=9, usuario_id=1, diagnostico_lote=None)
    template = env.get_template('_tab_historial.html')
    rendered = template.render(session={'user_mode': 'alice'}, registros={9:tanda}, **history_context())
    assert rendered.count('Close/Open (test)') == 1
    assert rendered.count('Estado final simulado') == 1
    assert 'SL 4.15</span>' in rendered and 'SL registrado: 4.1453999999999995' in rendered
    assert 'class="small text-muted text-end history-date-col"' in rendered
    assert 'class="text-end history-date-col"' in rendered
    import re
    assert re.search(r'>\s*2026-12-15\s*</td>', rendered)
    assert re.search(r'>\s*2026-12-16 00:00:00\s*</td>', rendered)
    assert rendered.count('class="history-asset-row"') == 2
    assert 'id="historyViewSelector"' in rendered
    assert 'Seguimiento de activos' in rendered and 'Evaluación de estrategias' in rendered
    assert 'CERRADAS' in rendered and 'OPS.' not in rendered
    assert rendered.index('data-symbol="AAA"') < rendered.index('data-symbol="ZZZ"')
    assets[0]['execution_model_label'] = 'Close/Close (test)'
    rendered = template.render(session={'user_mode': 'alice'}, registros={9:tanda}, **history_context())
    assert 'Close/Open (test)' in rendered and 'Close/Close (test)' in rendered


@pytest.mark.parametrize("view", ["tracking", "evaluation"])
def test_history_views_use_same_row_and_accredited_direction(view):
    from html.parser import HTMLParser
    from types import SimpleNamespace
    import pandas as pd
    from scenarios.BacktestWeb.history_summary import asset_summary, batch_summary
    from trading_engine.core.history_indicators import HISTORY_INDICATORS_KEY, capture_history_indicators

    class HistoryTable(HTMLParser):
        def __init__(self):
            super().__init__()
            self.sections = {"thead": [], "tbody": [], "tfoot": []}
            self.current = None
            self.in_asset = False

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "table" and "history-assets" in attrs.get("class", "").split():
                self.in_asset = True
            if self.in_asset and tag in self.sections:
                self.current = tag
            if self.in_asset and tag in ("td", "th") and "data-history-column" in attrs:
                self.sections[self.current].append(attrs)

        def handle_endtag(self, tag):
            if self.in_asset and tag == "table":
                self.in_asset = False

    record = dict(id=19, symbol="SAN.MC", intervalo="1d", return_pct=1, sharpe_ratio=1,
                  max_drawdown=-1, win_rate=0, total_trades=0, profit_factor=0,
                  execution_model_label="Close/Open")
    close = pd.Series([100, 103, 105, 101, 109, 110],
                      index=pd.date_range("2026-01-01", periods=6))
    snapshot = capture_history_indicators(close, 2, 2)
    state = dict(as_of=snapshot["as_of"], last_close=110,
                 open_positions=[dict(tag="T1", size=20, stop=95)], pending_signals=[])
    params = {HISTORY_INDICATORS_KEY: snapshot, "momentum_period": 2, "momentum_ema_period": 2}
    summary = asset_summary(SimpleNamespace(**record), params, state)
    record["history_summary"] = summary
    record["history_row"] = project_history_row(summary, state, symbol=record["symbol"])
    tanda = dict(activos=[record], summary=batch_summary([summary]), fecha="2026-01-06",
                 titulo_estrategia="EMA", usuario_nombre="alice", id_tanda=9, usuario_id=2,
                 diagnostico_lote=None)
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    env.globals["url_for"] = lambda endpoint, **kwargs: "/" + endpoint
    page = env.get_template("_tab_historial.html").render(
        session={"user_mode": "alice"}, registros={9: tanda},
        **dict(history_context(), default_history_view=view))
    parser = HistoryTable()
    parser.feed(page)
    for section in parser.sections.values():
        assert len(section) == len(HISTORY_COLUMNS)
        keys = [cell["data-history-column"] for cell in section if "hidden" not in cell]
        assert keys == list(HISTORY_VIEWS[view]["columns"])
    cells = {cell["data-history-column"]: cell for cell in parser.sections["tbody"]}
    assert float(cells["momentum"]["data-sort"]) == snapshot["momentum"]
    assert cells["momentum"]["data-direction"] == ("up" if snapshot["momentum_change_pp"] > 0 else "down")
    assert float(cells["stop_distance"]["data-sort"]) == 100 * 15 / 110
    assert cells["closed"]["data-sort"] == "0"
    assert cells["profit_factor"]["data-sort"] == ""
    assert cells["win_rate_pct"]["data-sort"] == ""
    assert page.count('data-symbol="SAN.MC"') == 1


@pytest.mark.parametrize("user", ["alice", "admin"])
def test_history_column_editor_is_catalog_driven_and_not_strategy_config(user):
    from html.parser import HTMLParser

    class Editor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.choices = {}
            self.editor = False
            self.controls = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if attrs.get("id") == "historyColumnsModal":
                self.editor = True
            if self.editor and "data-history-choice" in attrs:
                self.choices[attrs["data-history-choice"]] = attrs
            if self.editor and attrs.get("id") in (
                    "historyColumnOrder", "historyColumnUp", "historyColumnDown",
                    "historyColumnsReset", "historyColumnsApply"):
                self.controls.append((tag, attrs))

    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    env.globals["url_for"] = lambda endpoint, **kwargs: "/" + endpoint
    page = env.get_template("_tab_historial.html").render(
        session={"user_mode": user}, registros={}, **history_context())
    parser = Editor()
    parser.feed(page)
    assert page.count('id="historyColumnsModal"') == 1
    assert 'data-bs-target="#historyColumnsModal"' in page
    assert len(parser.choices) == len(HISTORY_COLUMNS)
    for column in HISTORY_COLUMNS:
        choice = parser.choices[column["key"]]
        assert choice["data-label"] == column["label"]
        assert choice["type"] == "checkbox"
        assert "name" not in choice
        assert ("disabled" in choice) == (column["key"] == "symbol")
        assert ("checked" in choice) == (column["key"] == "symbol")
    assert len(parser.controls) == 5
    for tag, attrs in parser.controls:
        assert "name" not in attrs
        if tag == "button":
            assert attrs["type"] == "button"


@pytest.mark.parametrize("user", ["alice", "admin"])
def test_history_sort_editor_uses_only_sortable_catalog_keys(user):
    from html.parser import HTMLParser
    from types import SimpleNamespace
    from scenarios.BacktestWeb.history_summary import asset_summary, batch_summary

    class SortMarkup(HTMLParser):
        def __init__(self):
            super().__init__()
            self.choices = {}
            self.headers = {}
            self.controls = {}

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if "data-history-choice" in attrs:
                self.choices[attrs["data-history-choice"]] = attrs.get("data-sort-kind")
            if tag == "th" and "data-history-column" in attrs:
                self.headers[attrs["data-history-column"]] = attrs
            if attrs.get("id") in ("historySortAddColumn", "historySortAdd",
                                   "historySortReset", "historySortApply"):
                self.controls[attrs["id"]] = (tag, attrs)

    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    env.globals["url_for"] = lambda endpoint, **kwargs: "/" + kwargs.get("filename", endpoint)
    record = dict(id=19, symbol="SAN.MC", intervalo="1d", return_pct=1, sharpe_ratio=1,
                  max_drawdown=-1, win_rate=0, total_trades=0, profit_factor=0,
                  execution_model_label="Close/Open")
    record["history_summary"] = asset_summary(SimpleNamespace(**record), {}, None)
    record["history_row"] = project_history_row(record["history_summary"], None, symbol=record["symbol"])
    tanda = dict(activos=[record], summary=batch_summary([record["history_summary"]]),
                 fecha="2026-12-24", titulo_estrategia="EMA", usuario_nombre=user,
                 id_tanda=9, usuario_id=2, diagnostico_lote=None)
    page = env.get_template("_tab_historial.html").render(
        session={"user_mode": user}, registros={9: tanda}, **history_context())
    parser = SortMarkup()
    parser.feed(page)
    assert page.count('id="historySortModal"') == 1
    assert 'data-bs-target="#historySortModal"' in page
    assert '<script src="/js/history_sort.js"></script>' in page
    assert page.index('/js/history_sort.js') < page.index('function sortHistoryTable')
    for column in HISTORY_COLUMNS:
        key = column["key"]
        kind = column["kind"] if column["sortable"] else None
        assert parser.choices[key] == kind
        assert parser.headers[key].get("data-sort-kind") == kind
        assert parser.headers[key].get("aria-sort") == ("ascending" if key == "symbol" else None)
        assert parser.headers[key].get("data-sort-priority") == ("1" if key == "symbol" else None)
    assert len(parser.controls) == 4
    for tag, attrs in parser.controls.values():
        assert "name" not in attrs
        if tag == "button":
            assert attrs["type"] == "button"


DYNAMIC_SAMPLE_COLUMNS = """
END_DATE
_FULL_EQUITY
atr_enabled
atr_max
atr_min
atr_period
bb_active
bb_ascendente
bb_buy_crossover
bb_descendente
bb_maximo
bb_minimo
bb_num_std
bb_sell_crossover
bb_window
bb_window_state
breakeven_enabled
breakeven_trigger_pct
cash
commission
destinatario_email
ema_buy_logic
ema_buy_logic_crossover
ema_config_version
ema_cruce_signal
ema_fast_above_slow_pct
ema_fast_period
ema_price_above_fast_pct
ema_price_above_slow_pct
ema_sell_logic
ema_sell_logic_crossover
ema_slow_ascendente
ema_slow_descendente
ema_slow_maximo
ema_slow_minimo
ema_slow_period
ema_v2_buy_change_mode
ema_v2_buy_confirmation_bars
ema_v2_buy_cross_down
ema_v2_buy_cross_up
ema_v2_buy_distance_approaching
ema_v2_buy_distance_diverging
ema_v2_buy_fast_above_slow
ema_v2_buy_fast_ascending
ema_v2_buy_fast_below_slow
ema_v2_buy_fast_descending
ema_v2_buy_fast_maximum
ema_v2_buy_fast_minimum
ema_v2_buy_lookback
ema_v2_buy_minimum_change_pp
ema_v2_buy_slow_ascending
ema_v2_buy_slow_descending
ema_v2_buy_slow_maximum
ema_v2_buy_slow_minimum
ema_v2_buy_spread_absolute_max
ema_v2_buy_spread_absolute_max_value
ema_v2_buy_spread_absolute_min
ema_v2_buy_spread_absolute_min_value
ema_v2_buy_spread_signed_max
ema_v2_buy_spread_signed_max_value
ema_v2_buy_spread_signed_min
ema_v2_buy_spread_signed_min_value
ema_v2_sell_change_mode
ema_v2_sell_confirmation_bars
ema_v2_sell_cross_down
ema_v2_sell_cross_up
ema_v2_sell_distance_approaching
ema_v2_sell_distance_diverging
ema_v2_sell_fast_above_slow
ema_v2_sell_fast_ascending
ema_v2_sell_fast_below_slow
ema_v2_sell_fast_descending
ema_v2_sell_fast_maximum
ema_v2_sell_fast_minimum
ema_v2_sell_lookback
ema_v2_sell_minimum_change_pp
ema_v2_sell_slow_ascending
ema_v2_sell_slow_descending
ema_v2_sell_slow_maximum
ema_v2_sell_slow_minimum
ema_v2_sell_spread_absolute_max
ema_v2_sell_spread_absolute_max_value
ema_v2_sell_spread_absolute_min
ema_v2_sell_spread_absolute_min_value
ema_v2_sell_spread_signed_max
ema_v2_sell_spread_signed_max_value
ema_v2_sell_spread_signed_min
ema_v2_sell_spread_signed_min_value
ema_v3_buy_change_mode
ema_v3_buy_confirmation_bars
ema_v3_buy_cross_down
ema_v3_buy_cross_down_role
ema_v3_buy_cross_up
ema_v3_buy_cross_up_role
ema_v3_buy_distance_approaching
ema_v3_buy_distance_approaching_role
ema_v3_buy_distance_diverging
ema_v3_buy_distance_diverging_role
ema_v3_buy_fast_above_slow
ema_v3_buy_fast_above_slow_role
ema_v3_buy_fast_ascending
ema_v3_buy_fast_ascending_role
ema_v3_buy_fast_below_slow
ema_v3_buy_fast_below_slow_role
ema_v3_buy_fast_descending
ema_v3_buy_fast_descending_role
ema_v3_buy_fast_maximum
ema_v3_buy_fast_maximum_role
ema_v3_buy_fast_minimum
ema_v3_buy_fast_minimum_role
ema_v3_buy_lookback
ema_v3_buy_minimum_change_pp
ema_v3_buy_slow_ascending
ema_v3_buy_slow_ascending_role
ema_v3_buy_slow_descending
ema_v3_buy_slow_descending_role
ema_v3_buy_slow_maximum
ema_v3_buy_slow_maximum_role
ema_v3_buy_slow_minimum
ema_v3_buy_slow_minimum_role
ema_v3_buy_spread_absolute_max
ema_v3_buy_spread_absolute_max_role
ema_v3_buy_spread_absolute_max_value
ema_v3_buy_spread_absolute_min
ema_v3_buy_spread_absolute_min_role
ema_v3_buy_spread_absolute_min_value
ema_v3_buy_spread_signed_max
ema_v3_buy_spread_signed_max_role
ema_v3_buy_spread_signed_max_value
ema_v3_buy_spread_signed_min
ema_v3_buy_spread_signed_min_role
ema_v3_buy_spread_signed_min_value
ema_v3_sell_change_mode
ema_v3_sell_confirmation_bars
ema_v3_sell_cross_down
ema_v3_sell_cross_down_role
ema_v3_sell_cross_up
ema_v3_sell_cross_up_role
ema_v3_sell_distance_approaching
ema_v3_sell_distance_approaching_role
ema_v3_sell_distance_diverging
ema_v3_sell_distance_diverging_role
ema_v3_sell_fast_above_slow
ema_v3_sell_fast_above_slow_role
ema_v3_sell_fast_ascending
ema_v3_sell_fast_ascending_role
ema_v3_sell_fast_below_slow
ema_v3_sell_fast_below_slow_role
ema_v3_sell_fast_descending
ema_v3_sell_fast_descending_role
ema_v3_sell_fast_maximum
ema_v3_sell_fast_maximum_role
ema_v3_sell_fast_minimum
ema_v3_sell_fast_minimum_role
ema_v3_sell_lookback
ema_v3_sell_minimum_change_pp
ema_v3_sell_slow_ascending
ema_v3_sell_slow_ascending_role
ema_v3_sell_slow_descending
ema_v3_sell_slow_descending_role
ema_v3_sell_slow_maximum
ema_v3_sell_slow_maximum_role
ema_v3_sell_slow_minimum
ema_v3_sell_slow_minimum_role
ema_v3_sell_spread_absolute_max
ema_v3_sell_spread_absolute_max_role
ema_v3_sell_spread_absolute_max_value
ema_v3_sell_spread_absolute_min
ema_v3_sell_spread_absolute_min_role
ema_v3_sell_spread_absolute_min_value
ema_v3_sell_spread_signed_max
ema_v3_sell_spread_signed_max_role
ema_v3_sell_spread_signed_max_value
ema_v3_sell_spread_signed_min
ema_v3_sell_spread_signed_min_role
ema_v3_sell_spread_signed_min_value
end_date
enviar_mail
filtro_fundamental
historial_retencion_autorizada
intervalo
macd
macd_ascendente
macd_buy_logic
macd_buy_logic_crossover
macd_descendente
macd_fast
macd_maximo
macd_minimo
macd_sell_logic
macd_sell_logic_crossover
macd_signal
macd_slow
margen_seguridad_active
margen_seguridad_ascendente
margen_seguridad_descendente
margen_seguridad_maximo
margen_seguridad_minimo
margen_seguridad_threshold
posicion_inicial_diagnostico
riesgo_max_drawdown
riesgo_max_trade
rsi
rsi_ascendente
rsi_buy_logic
rsi_descendente
rsi_high_level
rsi_low_level
rsi_maximo
rsi_minimo
rsi_period
rsi_sell_logic
rsi_strength_threshold
rsi_trailing_limit
start_date
stoch_fast
stoch_fast_ascendente
stoch_fast_buy_logic
stoch_fast_descendente
stoch_fast_high_level
stoch_fast_low_level
stoch_fast_maximo
stoch_fast_minimo
stoch_fast_period
stoch_fast_sell_logic
stoch_fast_smooth
stoch_mid
stoch_mid_ascendente
stoch_mid_buy_logic
stoch_mid_descendente
stoch_mid_high_level
stoch_mid_low_level
stoch_mid_maximo
stoch_mid_minimo
stoch_mid_period
stoch_mid_sell_logic
stoch_mid_smooth
stoch_slow
stoch_slow_ascendente
stoch_slow_buy_logic
stoch_slow_descendente
stoch_slow_high_level
stoch_slow_low_level
stoch_slow_maximo
stoch_slow_minimo
stoch_slow_period
stoch_slow_sell_logic
stoch_slow_smooth
stoploss_percentage_below_close
stoploss_swing_buffer
stoploss_swing_enabled
stoploss_swing_lookback
symbols_content
tanda_id
tandas_historial_max
ticker
trailing_pct_above
trailing_pct_below
user_id
user_mode
volume_active
volume_ascendente
volume_avg_multiplier
volume_descendente
volume_maximo
volume_minimo
volume_overshoot_count
volume_overshoot_threshold
volume_period
volumen_max_entrada
volumen_min_entrada
""".split()

DYNAMIC_SAMPLE_COLUMNS += ['momentum_active', 'momentum_period', 'momentum_ema_period', 'momentum_buy_cross_zero_up', 'momentum_buy_positive', 'momentum_buy_ascending', 'momentum_buy_minimum', 'momentum_buy_cross_ema_up', 'momentum_buy_above_ema', 'momentum_buy_ema_positive', 'momentum_buy_ema_ascending', 'momentum_sell_cross_zero_down', 'momentum_sell_negative', 'momentum_sell_descending', 'momentum_sell_maximum', 'momentum_sell_cross_ema_down', 'momentum_sell_below_ema', 'momentum_sell_ema_negative', 'momentum_sell_ema_descending', 'momentum_global_positive', 'momentum_global_ascending', 'momentum_global_above_ema', 'momentum_global_ema_ascending']

def test_dynamic_dictionary_coverage_and_roles():
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
    admin = env.get_template("_help_csv_exports.html").render(session={"user_mode": "admin"})
    normal = env.get_template("_help_csv_exports.html").render(session={"user_mode": "alice"})
    import re
    dictionary = env.get_template("_help_csv_dynamic.html").render()
    names = re.findall(r"<code>([^<]+)</code>", dictionary)
    assert len(names) == len(set(names)) == 294
    assert set(names) == set(DYNAMIC_SAMPLE_COLUMNS)
    for name in names:
        assert admin.count(f"<code>{name}</code>") == 1
        assert f"<code>{name}</code>" not in normal
    assert "<details" in dictionary
    assert "siguiente incremento" not in admin


def test_manual_covers_fixed_and_dynamic_columns():
    manual = (TEMPLATES.parents[2] / "docs/User/MANUAL_USUARIO_TRADINGCORE.md").read_text(encoding="utf-8")
    for name in DYNAMIC_SAMPLE_COLUMNS + COLUMNS:
        assert f"`{name}`" in manual
    assert "`Usuario / Usuario Propietario`" in manual
    assert "`Tanda / ID Tanda`" in manual
