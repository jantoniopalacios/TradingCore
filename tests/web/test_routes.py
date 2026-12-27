import sys
from pathlib import Path
import pytest
from trading_engine.core.database_pg import ENGINE_OPTIONS

# AÃ±adimos la raÃ­z al path para que encuentre 'trading_engine' y 'scenarios'
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Importamos usando la ruta completa de paquete
from scenarios.BacktestWeb.app import create_app
from scenarios.BacktestWeb.configuracion import DB_URI

from scenarios.BacktestWeb.routes.config_helpers import _build_config_params_from_form_data
from scenarios.BacktestWeb.routes.main_bp import SAVEABLE_BOOLEAN_FIELDS

@pytest.fixture
def client(monkeypatch):
    import scenarios.BacktestWeb.app as app_module

    monkeypatch.setattr(app_module, "DB_URI", "sqlite:///:memory:")
    monkeypatch.setattr(app_module, "ENGINE_OPTIONS", {})

    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as client:
        with app.app_context():
            yield client

def test_config_resurrected(client):
    """Verifica que la limpieza de CSV no rompiÃ³ la carga de DB_URI"""
    print(f"\n[INFO] DB_URI detectada: {DB_URI}")
    assert "postgresql" in DB_URI
    assert "localhost" in DB_URI
    assert ENGINE_OPTIONS['pool_pre_ping'] is True

def test_index_without_csv(client):
    """Verifica que el index carga sin archivos fÃ­sicos de sÃ­mbolos"""
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'
    
    response = client.get('/')
    assert response.status_code == 200
    print("âœ… Sistema validado: Index operativo 100% DB.")

def test_scheduler_script_path_exists():
    """Verifica que la ruta configurada para el scheduler apunta a un script existente."""
    from scenarios.BacktestWeb.routes.main_bp import SCHEDULER_SCRIPT_PATH

    assert SCHEDULER_SCRIPT_PATH.exists()
    assert SCHEDULER_SCRIPT_PATH.name == "backtest_scheduler.py"


def test_database_url_uses_default_connection_values():
    import os
    import pytest
    from trading_engine.core.database_pg import DATABASE_URL

    env_vars = [
        "TRADINGCORE_DB_USER",
        "TRADINGCORE_DB_PASS",
        "TRADINGCORE_DB_HOST",
        "TRADINGCORE_DB_PORT",
        "TRADINGCORE_DB_NAME",
    ]

    if any(os.getenv(name) is not None for name in env_vars):
        pytest.skip("La conexión de BD está sobrescrita mediante variables de entorno")

    assert DATABASE_URL == "postgresql+pg8000://postgres:admin@localhost:5433/trading_db"

def test_scheduler_reuses_core_database_url():
    from scripts.scheduler.backtest_scheduler import DATABASE_URL as scheduler_database_url
    from trading_engine.core.database_pg import DATABASE_URL

    assert scheduler_database_url == DATABASE_URL

def test_scheduler_truthy_helper():
    from scripts.scheduler.backtest_scheduler import _es_verdadero

    assert _es_verdadero(True) is True
    assert _es_verdadero(False) is False
    assert _es_verdadero("true") is True
    assert _es_verdadero("1") is True
    assert _es_verdadero("yes") is True
    assert _es_verdadero("false") is False
    assert _es_verdadero("0") is False
    assert _es_verdadero("no") is False


def test_scheduler_utc_now_iso_format():
    from datetime import datetime, timezone
    from scripts.scheduler.backtest_scheduler import _utc_now_iso

    value = _utc_now_iso()

    parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)

    assert parsed.tzinfo == timezone.utc

def test_scheduler_paths_match_web_paths():
    from scripts.scheduler.backtest_scheduler import (
        STATUS_FILE_PATH,
        PID_FILE_PATH,
    )
    from scenarios.BacktestWeb.routes.main_bp import (
        SCHEDULER_STATUS_PATH,
        SCHEDULER_PID_PATH,
    )

    assert STATUS_FILE_PATH == SCHEDULER_STATUS_PATH
    assert PID_FILE_PATH == SCHEDULER_PID_PATH


def test_backtest_status_idle(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'

    response = client.get('/backtest_status')

    assert response.status_code == 200
    assert response.get_json()['status'] == 'idle'


def test_scheduler_status_requires_admin(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/scheduler/status')

    assert response.status_code == 403
    assert response.get_json()['status'] == 'error'


def test_graph_cache_helpers_without_snapshot():
    from types import SimpleNamespace
    from scenarios.BacktestWeb.routes.graph_cache import (
        _graph_cache_file_for_result,
        _graph_snapshot_file_for_result,
        _read_graph_snapshot_payload,
    )

    resultado = SimpleNamespace(id=123, usuario_id=7, symbol="AAPL")

    assert str(_graph_cache_file_for_result(resultado)).endswith("bt_123_AAPL.html")
    assert str(_graph_snapshot_file_for_result(resultado)).endswith("bt_123_AAPL_snapshot.json.gz")
    assert _read_graph_snapshot_payload(resultado) is None


def test_view_graph_requires_login(client):
    response = client.get('/backtest/ver_grafico/999999')

    assert response.status_code == 302
    assert response.headers['Location'] == '/login'


def test_view_graph_missing_result_returns_404(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'

    response = client.get('/backtest/ver_grafico/999999')

    assert response.status_code == 404


@pytest.mark.parametrize('existing_title', [True, False])
def test_view_graph_uses_legacy_html_fallback(client, monkeypatch, existing_title):
    from scenarios.BacktestWeb.database import db, ResultadoBacktest, Usuario
    import scenarios.BacktestWeb.routes.main_bp as main_bp

    user = Usuario(username='legacy_graph_user', password='123')
    db.session.add(user)
    db.session.flush()
    resultado = ResultadoBacktest(
        usuario_id=user.id,
        id_estrategia=1,
        symbol='AAPL',
        intervalo='1d',
        grafico_html=('<html>' + ('<head><title>Old title</title></head>' if existing_title else '')
                      + '<body><div>LEGACY_GRAPH</div></body></html>'),
    )
    db.session.add(resultado)
    db.session.commit()

    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'

    monkeypatch.setattr(main_bp, '_regenerate_graph_html_on_demand', lambda resultado, user_mode: None)

    response = client.get(f'/backtest/ver_grafico/{resultado.id}')

    assert response.status_code == 200
    assert 'LEGACY_GRAPH' in response.get_data(as_text=True)
    assert '<title>AAPL | 1d | BASE | Tanda 1</title>' in response.get_data(as_text=True)
    assert 'Old title' not in response.get_data(as_text=True)
    assert '<title>AAPL' not in resultado.grafico_html


def test_view_graph_returns_unavailable_message_when_no_graph(client, monkeypatch):
    from scenarios.BacktestWeb.database import db, ResultadoBacktest, Usuario
    import scenarios.BacktestWeb.routes.main_bp as main_bp

    user = Usuario(username='empty_graph_user', password='123')
    db.session.add(user)
    db.session.flush()
    resultado = ResultadoBacktest(
        usuario_id=user.id,
        id_estrategia=1,
        symbol='AAPL',
        grafico_html=None,
    )
    db.session.add(resultado)
    db.session.commit()

    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'

    monkeypatch.setattr(main_bp, '_regenerate_graph_html_on_demand', lambda resultado, user_mode: None)

    response = client.get(f'/backtest/ver_grafico/{resultado.id}')

    assert response.status_code == 200
    assert 'Grafico no disponible para este backtest' in response.get_data(as_text=True)


def test_render_native_backtest_html_returns_html_and_cleans_temp_file():
    from pathlib import Path
    from scenarios.BacktestWeb.routes.graph_render import _render_native_backtest_html

    import pandas as pd
    from backtesting import Backtest, Strategy

    from trading_engine.core.execution_journal import ExecutionJournal

    class Probe(Strategy):
        native_stop_enabled = True

        def buy(self, **kwargs):
            return super().buy(size=10, **kwargs)

        def init(self):
            self._execution_journal = ExecutionJournal()

        def next(self):
            event = {'Fecha': str(self.data.index[-1])}
            if len(self.data) == 2:
                self.my_stop_loss = 95.1234
                self._execution_journal.request_entry(self, event)
            if len(self.data) == 4 and self.trades:
                self._execution_journal.record_stop_update(
                    self, event, native_stop=100.1234, source='Swing')

        def pending_signals(self):
            return [{'Tipo': 'VENTA', 'Fecha': '2026-01-08 00:00:00',
                     'Trade_Tag': 'TC-1', 'Descripcion': 'Prueba'}]

    prices = [100, 101, 103, 105, 108, 110, 112, 114]
    data = pd.DataFrame(dict(Open=prices, High=[p+2 for p in prices],
                             Low=[p-2 for p in prices], Close=prices, Volume=1000),
                        index=pd.date_range('2026-01-01', periods=8))
    bt = Backtest(data, Probe, cash=10000, finalize_trades=False)
    stats = bt.run()
    native_plot = bt.plot
    paths = []

    def tracked_plot(**kwargs):
        paths.append(kwargs['filename'])
        return native_plot(**kwargs)

    bt.plot = tracked_plot
    html = _render_native_backtest_html(bt, 123)
    assert 'Compra' in html
    assert 'Posicion simulada abierta' in html
    assert 'Posicion abierta (valoracion)' not in html
    assert 'Senal pendiente VENTA' not in html
    assert 'Equity' in html
    assert 'Momentum (14) / EMA-MOM (9)' in html
    assert 'Stop Loss' in html
    assert 'Swing' in html
    assert '100.1234' in html
    assert 'Ejecucion simulada' not in html
    assert len(stats['_trades']) == 0
    assert stats['Equity Final [$]'] == 10110
    assert paths and not Path(paths[0]).exists()


@pytest.mark.parametrize('entry, exit_bar, expected', [
    (2, None, [(2, 3.5, 95.1234), (3.5, 7, 100.1234)]),
    (1, 5, [(1.5, 3.5, 95.1234), (3.5, 5, 100.1234)]),
    (2, 2, [(2, 2, 95.1234)]),
])
def test_stop_segments_respect_native_protection_lifetime(entry, exit_bar, expected):
    from types import SimpleNamespace
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_render import _stop_segments

    def protection(bar, level, source):
        return dict(active_from_bar=bar, level=level, source=source,
                    event={'Fecha': '2026-01-01'})

    journal = SimpleNamespace(protection_history={
        'TC-1': [protection(2, 95.1234, 'TrailingBase'),
                 protection(4, 100.1234, 'Swing'),
                 protection(8, 110, 'BreakEven')],
        'rejected': [protection(2, 90, 'TrailingBase')],
    })
    trade = SimpleNamespace(tag='TC-1', entry_bar=entry, exit_bar=exit_bar)
    strategy = SimpleNamespace(_execution_journal=journal,
                               trades=[trade] if exit_bar is None else [],
                               closed_trades=[] if exit_bar is None else [trade])
    segments = _stop_segments(strategy, pd.date_range('2026-01-01', periods=8))
    horizontal = [r for r in segments if r['y0'] == r['y1']]
    assert [(r['x0'], r['x1'], r['level']) for r in horizontal] == expected
    assert all(r['tag'] == 'TC-1' for r in segments)
    assert all(r['x0'] == r['x1'] or r['y0'] == r['y1'] for r in segments)
    assert horizontal[0]['effective'] == '2026-01-03 00:00:00'


def test_stop_segments_connect_all_consecutive_updates():
    from types import SimpleNamespace
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_render import _stop_segments
    events = [dict(active_from_bar=bar, level=level, source='Swing', event={})
              for bar, level in [(2, 95), (4, 100), (6, 105), (7, 107)]]
    strategy = SimpleNamespace(
        _execution_journal=SimpleNamespace(protection_history={'TC-1': events}),
        trades=[SimpleNamespace(tag='TC-1', entry_bar=2, exit_bar=None)], closed_trades=[])
    segments = _stop_segments(strategy, pd.date_range('2026-01-01', periods=8))
    assert [(r['x0'], r['y0'], r['y1']) for r in segments if r['y0'] != r['y1']] == [
        (3.5, 95, 100), (5.5, 100, 105), (6.5, 105, 107)]


def test_momentum_panel_with_closed_trade(monkeypatch):
    import pandas as pd
    from backtesting import Backtest, Strategy
    from scenarios.BacktestWeb.routes.graph_render import _render_native_backtest_html

    class Probe(Strategy):
        momentum_period = 3
        momentum_ema_period = 2

        def init(self):
            pass

        def next(self):
            if len(self.data) == 2:
                self.buy(size=1)
            if len(self.data) == 5:
                self.position.close()

    prices = list(range(100, 120))
    data = pd.DataFrame(dict(Open=prices, High=[p+2 for p in prices],
                             Low=[p-2 for p in prices], Close=prices, Volume=1000),
                        index=pd.date_range('2026-01-01', periods=len(prices)))
    bt = Backtest(data, Probe, cash=10000)
    stats = bt.run()
    assert len(stats['_trades']) == 1
    from scenarios.BacktestWeb.routes import graph_render
    original_file_html = graph_render.file_html

    def inspect_layout(layout, *args, **kwargs):
        price, _ = graph_render._native_price_panel(layout)
        panel = next(child for child, *_ in layout.children
                     if getattr(getattr(child, 'title', None), 'text', '') ==
                     'Momentum (3) / EMA-MOM (2)')
        assert panel.x_range is price.x_range
        assert panel.width == price.width
        assert panel.sizing_mode == (price.sizing_mode or 'stretch_width')
        assert panel.toolbar_location is None
        assert panel.min_border_left == price.min_border_left
        assert panel.min_border_right == price.min_border_right
        assert panel.xaxis[0].visible
        assert all(not axis.visible for child, *_ in layout.children
                   if child is not panel for axis in getattr(child, 'xaxis', ()))
        return original_file_html(layout, *args, **kwargs)

    monkeypatch.setattr(graph_render, 'file_html', inspect_layout)
    html = _render_native_backtest_html(bt, 124)
    assert 'Momentum (3) / EMA-MOM (2)' in html
    assert 'Equity' in html


def test_render_native_backtest_html_cleans_temp_file_when_plot_fails():
    from pathlib import Path
    from scenarios.BacktestWeb.routes.graph_render import _render_native_backtest_html

    class FailingBacktestResult:
        filename = None

        def plot(self, filename, open_browser=False, **kwargs):
            self.filename = filename
            raise RuntimeError('plot failed')

    fake_bt_result = FailingBacktestResult()

    with pytest.raises(RuntimeError, match='plot failed'):
        _render_native_backtest_html(fake_bt_result, 123)

    assert not Path(fake_bt_result.filename).exists()


def test_effective_graph_config_uses_historical_params():
    from types import SimpleNamespace
    from scenarios.BacktestWeb.routes.config_helpers import _build_effective_graph_config

    resultado = SimpleNamespace(
        params_tecnicos='{"start_date": "2024-02-01", "end_date": "2024-02-29", "intervalo": "1wk", "_history_indicators": "fake"}',
        fecha_inicio_datos=None,
        fecha_fin_datos=None,
        intervalo=None,
    )
    config_final, start_date, end_date, intervalo = _build_effective_graph_config(resultado)

    assert (start_date, end_date, intervalo) == ('2024-02-01', '2024-02-29', '1wk')
    assert '_history_indicators' not in config_final
    assert config_final['start_date'] == config_final['START_DATE'] == start_date
    assert config_final['end_date'] == config_final['END_DATE'] == end_date
    assert config_final['intervalo'] == config_final['INTERVAL'] == intervalo


def test_effective_graph_config_result_dates_have_priority():
    from types import SimpleNamespace
    from scenarios.BacktestWeb.routes.config_helpers import _build_effective_graph_config

    resultado = SimpleNamespace(
        params_tecnicos='{"start_date": "2024-02-01", "end_date": "2024-02-29", "intervalo": "1wk"}',
        fecha_inicio_datos='2024-03-01',
        fecha_fin_datos='2024-03-31',
        intervalo='1h',
    )
    config_final, start_date, end_date, intervalo = _build_effective_graph_config(resultado)

    assert (start_date, end_date, intervalo) == ('2024-03-01', '2024-03-31', '1h')
    assert config_final['start_date'] == config_final['START_DATE'] == start_date
    assert config_final['end_date'] == config_final['END_DATE'] == end_date
    assert config_final['intervalo'] == config_final['INTERVAL'] == intervalo


def test_effective_graph_config_invalid_params_json_returns_none():
    from types import SimpleNamespace
    from scenarios.BacktestWeb.routes.config_helpers import _build_effective_graph_config

    resultado = SimpleNamespace(
        params_tecnicos='{invalid json',
        fecha_inicio_datos=None,
        fecha_fin_datos=None,
        intervalo=None,
    )
    assert _build_effective_graph_config(resultado) is None


def test_effective_graph_config_missing_date_returns_none():
    from types import SimpleNamespace
    from scenarios.BacktestWeb.routes.config_helpers import _build_effective_graph_config

    resultado = SimpleNamespace(
        params_tecnicos=None,
        fecha_inicio_datos=None,
        fecha_fin_datos='2024-01-31',
        intervalo=None,
    )

    assert _build_effective_graph_config(resultado) is None


def test_load_graph_market_data_returns_filtered_symbol():
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_data import _load_graph_market_data

    market_data = pd.DataFrame([
        {'Symbol': 'AAPL', 'Close': 100},
        {'Symbol': 'MSFT', 'Close': 200},
    ])

    def descargar_datos_func(*args):
        return market_data

    result = _load_graph_market_data(
        'AAPL', '2024-01-01', '2024-01-31', '1d',
        Path('Data_files'), descargar_datos_func, pd.DataFrame,
    )

    assert set(result) == {'AAPL'}
    assert result['AAPL']['Symbol'].tolist() == ['AAPL']


def test_load_graph_market_data_returns_none_when_download_empty():
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_data import _load_graph_market_data

    def descargar_datos_func(*args):
        return pd.DataFrame()

    result = _load_graph_market_data(
        'AAPL', '2024-01-01', '2024-01-31', '1d',
        Path('Data_files'), descargar_datos_func, pd.DataFrame,
    )

    assert result is None


def test_load_graph_market_data_returns_none_when_symbol_missing():
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_data import _load_graph_market_data

    market_data = pd.DataFrame([
        {'Symbol': 'MSFT', 'Close': 200},
    ])

    def descargar_datos_func(*args):
        return market_data

    result = _load_graph_market_data(
        'AAPL', '2024-01-01', '2024-01-31', '1d',
        Path('Data_files'), descargar_datos_func, pd.DataFrame,
    )

    assert result is None


def test_run_graph_backtest_returns_symbol_result():
    from scenarios.BacktestWeb.routes.graph_data import _run_graph_backtest

    calls = []
    objeto_resultado = {'stats': 'ok'}

    def fake_run_backtest(stocks_data_dict, system_cls, config_final, symbols, bar_count, logger):
        calls.append((stocks_data_dict, system_cls, config_final, symbols, bar_count, logger))
        import pandas as pd
        results = pd.DataFrame([{'Symbol': 'AAPL'}])
        results.attrs['execution_states'] = {'AAPL': {'as_of': '2026-12-24T00:00:00'}}
        results.attrs['history_indicators'] = {'AAPL': {'momentum': 3.5}, 'MSFT': {'momentum': 9.}}
        return results, pd.DataFrame(), {'AAPL': objeto_resultado}

    stocks_dict = {'AAPL': 'df'}
    sys_cls = object()
    cfg = {'param': 1}
    logger_obj = object()

    result = _run_graph_backtest(
        stocks_dict, sys_cls, cfg, 'AAPL', fake_run_backtest, logger_obj
    )

    assert result[0] is objeto_resultado
    assert result[1]['Symbol'] == 'AAPL'
    assert result[3] == {'as_of': '2026-12-24T00:00:00'}
    assert result[4] == {'momentum': 3.5}
    assert len(calls) == 1
    assert calls[0] == (stocks_dict, sys_cls, cfg, ['AAPL'], 20, logger_obj)


def test_run_graph_backtest_returns_none_when_symbol_missing():
    from scenarios.BacktestWeb.routes.graph_data import _run_graph_backtest

    def fake_run_backtest_empty(*args):
        return None, None, {}

    result_empty = _run_graph_backtest(
        {}, None, {}, 'AAPL', fake_run_backtest_empty, None
    )
    assert result_empty is None

    def fake_run_backtest_none(*args):
        return None, None, None

    result_none = _run_graph_backtest(
        {}, None, {}, 'AAPL', fake_run_backtest_none, None
    )
    assert result_none is None


def test_scheduler_pid_helper_removes_invalid_pid_file(tmp_path):
    from scenarios.BacktestWeb.routes.scheduler_helpers import _is_scheduler_running_from_pid

    pid_path = tmp_path / "backtest_scheduler.pid"
    pid_path.write_text("abc", encoding="utf-8")

    result = _is_scheduler_running_from_pid(pid_path)

    assert result is False
    assert not pid_path.exists()


def test_scheduler_pid_helper_removes_orphan_pid_file(tmp_path):
    from scenarios.BacktestWeb.routes.scheduler_helpers import _is_scheduler_running_from_pid

    pid_path = tmp_path / "backtest_scheduler.pid"
    pid_path.write_text("999999", encoding="utf-8")

    result = _is_scheduler_running_from_pid(pid_path)

    assert result is False
    assert not pid_path.exists()


# ----------------------------------------------------------------------
# --- CONTROL DE ACCESO A DOCUMENTACIÓN (docs/) POR ROL ---
# ----------------------------------------------------------------------

def test_is_docs_path_allowed_admin_sees_everything():
    from pathlib import Path
    from scenarios.BacktestWeb.file_handler import is_docs_path_allowed

    assert is_docs_path_allowed(Path("ARCHITECTURE.md"), is_admin=True) is True
    assert is_docs_path_allowed(Path("api/motor_core.md"), is_admin=True) is True


def test_is_docs_path_allowed_user_only_sees_manual():
    from pathlib import Path
    from scenarios.BacktestWeb.file_handler import is_docs_path_allowed

    # Manual permitido
    assert is_docs_path_allowed(Path("User/MANUAL_USUARIO_TRADINGCORE.md"), is_admin=False) is True

    # Directorio padre necesario para construir el árbol
    assert is_docs_path_allowed(Path("User"), is_admin=False) is True

    # Resto de documentación no autorizada
    assert is_docs_path_allowed(Path("README.md"), is_admin=False) is False
    assert is_docs_path_allowed(Path("Guides/QUICK_START_BACKTEST_WEB.md"), is_admin=False) is False
    assert is_docs_path_allowed(Path("Guides/GUIA_COMBINACION_INDICADORES.md"), is_admin=False) is False
    assert is_docs_path_allowed(Path("Guides/GUIA_STOPS_Y_PROTECCION.md"), is_admin=False) is False
    assert is_docs_path_allowed(Path("Guides"), is_admin=False) is False
    assert is_docs_path_allowed(Path("ARCHITECTURE.md"), is_admin=False) is False
    assert is_docs_path_allowed(Path("api/motor_core.md"), is_admin=False) is False
    assert is_docs_path_allowed(Path("api"), is_admin=False) is False


def test_is_docs_path_allowed_rejects_traversal():
    from pathlib import Path
    from scenarios.BacktestWeb.file_handler import is_docs_path_allowed

    assert is_docs_path_allowed(Path("../secrets.env"), is_admin=False) is False
    assert is_docs_path_allowed(Path("Guides/../../secrets.env"), is_admin=False) is False

    # El veto de traversal se aplica también a admin.
    assert is_docs_path_allowed(Path("../secrets.env"), is_admin=True) is False

    # Rutas absolutas rechazadas para ambos roles, construidas de forma portable.
    absolute_path = Path.cwd().anchor + "etc" if Path.cwd().anchor else "/etc"
    absolute_path = Path(absolute_path) / "secrets.env"
    assert is_docs_path_allowed(absolute_path, is_admin=False) is False
    assert is_docs_path_allowed(absolute_path, is_admin=True) is False


def test_view_file_user_can_open_user_manual(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/view_file/docs/User/MANUAL_USUARIO_TRADINGCORE.md')

    assert response.status_code == 200


def test_view_file_user_forbidden_for_readme(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/view_file/docs/README.md')

    assert response.status_code == 403


def test_view_file_user_forbidden_for_quick_start(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/view_file/docs/Guides/QUICK_START_BACKTEST_WEB.md')

    assert response.status_code == 403


def test_view_file_user_forbidden_for_architecture(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/view_file/docs/ARCHITECTURE.md')

    assert response.status_code == 403


def test_view_file_user_forbidden_for_api_docs(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/view_file/docs/api/motor_core.md')

    assert response.status_code == 403


def test_view_file_admin_can_open_architecture(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'

    response = client.get('/view_file/docs/ARCHITECTURE.md')

    assert response.status_code == 200


def test_view_file_user_still_forbidden_for_logs(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'user'

    response = client.get('/view_file/logs/trading_app.log')

    assert response.status_code == 403


def test_view_file_rejects_path_traversal(client):
    with client.session_transaction() as sess:
        sess['logged_in'] = True
        sess['user_mode'] = 'admin'

    response = client.get('/view_file/docs/../configuracion.py')

    assert response.status_code in (400, 403, 404)
    assert response.status_code != 200


def test_directory_tree_for_user_excludes_technical_docs():
    from scenarios.BacktestWeb.file_handler import get_directory_tree, is_docs_path_allowed
    from scenarios.BacktestWeb.configuracion import PROJECT_ROOT

    docs_dir = PROJECT_ROOT / "docs"
    tree = get_directory_tree(docs_dir, is_admin=False, path_filter=is_docs_path_allowed)

    def collect_names(nodes):
        names = []
        for node in nodes:
            names.append(node['name'])
            if node['children']:
                names.extend(collect_names(node['children']))
        return names

    all_names = collect_names(tree)

    assert 'User' in all_names
    assert 'MANUAL_USUARIO_TRADINGCORE.md' in all_names
    assert 'README.md' not in all_names
    assert 'Guides' not in all_names
    assert 'ARCHITECTURE.md' not in all_names
    assert 'api' not in all_names
    assert 'Index' not in all_names
    assert 'Plans' not in all_names

def test_build_config_params_sets_missing_saveable_booleans_to_false():
    form_data = {
        "cash": "10000",
    }

    result = _build_config_params_from_form_data(
        form_data,
        SAVEABLE_BOOLEAN_FIELDS,
        include_dates=False,
    )

    assert result["atr_enabled"] == "False"
    assert result["margen_seguridad_minimo"] == "False"
    assert result["volume_minimo"] == "False"
    assert result["stoploss_swing_enabled"] == "False"


def test_build_config_params_sets_present_saveable_booleans_to_true():
    form_data = {
        "atr_enabled": "True",
        "margen_seguridad_minimo": "True",
        "volume_minimo": "True",
        "stoploss_swing_enabled": "1",
    }

    result = _build_config_params_from_form_data(
        form_data,
        SAVEABLE_BOOLEAN_FIELDS,
        include_dates=False,
    )

    assert result["atr_enabled"] == "True"
    assert result["margen_seguridad_minimo"] == "True"
    assert result["volume_minimo"] == "True"
    assert result["stoploss_swing_enabled"] == "True"


def test_historical_graph_strategy_configuration_is_isolated():
    from scenarios.BacktestWeb.configuracion import configurar_clase_estrategia
    from scenarios.BacktestWeb.estrategia_system import System

    before = dict(vars(System))
    first = type('HistoricalFirst', (System,), {})
    second = type('HistoricalSecond', (System,), {})
    configurar_clase_estrategia({'ema_slow_period': 175, 'ema_config_version': 3}, first)
    configurar_clase_estrategia({'ema_slow_period': 75, 'ema_config_version': 3}, second)
    assert first.ema_slow_period == 175
    assert second.ema_slow_period == 75
    assert first.ema_buy is not second.ema_buy
    assert dict(vars(System)) == before


def test_graph_comparison_detects_differences():
    from types import SimpleNamespace
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_data import _graph_comparison
    result = SimpleNamespace(return_pct=5., max_drawdown=-2., total_trades=0,
                             sharpe_ratio=0., profit_factor=0., win_rate=0., trades=[])
    metrics = {'Return [%]': 5., 'Max. Drawdown [%]': -2., 'Total Trades': 0,
               'Sharpe Ratio': 0., 'Profit Factor': 0., 'Win Rate [%]': 0.}
    state = {'equity_final': 10500.}
    assert _graph_comparison(result, metrics, pd.DataFrame(), state, state) == []
    metrics['Return [%]'] = 7.
    assert any('Return [%]' in d for d in _graph_comparison(result, metrics, pd.DataFrame(), state, state))
    assert any('estado final' in d for d in _graph_comparison(result, metrics, pd.DataFrame(), state, {}))


@pytest.mark.parametrize('model', ['close_open', 'close_close'])
def test_graph_comparison_accepts_only_missing_native_stop_metadata(model):
    from types import SimpleNamespace
    import pandas as pd
    from scenarios.BacktestWeb.routes.graph_data import _graph_comparison
    result = SimpleNamespace(return_pct=5., max_drawdown=-2., total_trades=0,
                             sharpe_ratio=0., profit_factor=0., win_rate=0., trades=[])
    metrics = {'Return [%]': 5., 'Max. Drawdown [%]': -2., 'Total Trades': 0,
               'Sharpe Ratio': 0., 'Profit Factor': 0., 'Win Rate [%]': 0.}
    old = dict(execution_model=model, execution_model_version='motor01_native_v1',
               equity_final=10500., open_positions=[], pending_signals=[])
    new = dict(old, native_stop_enabled=True)
    assert _graph_comparison(result, metrics, pd.DataFrame(), new, old) == []
    assert 'native_stop_enabled' not in old
    for changed in (dict(old, native_stop_enabled=False), dict(old, equity_final=10000.),
                    dict(old, execution_model_version='unknown'), dict(old, pending_signals=['VENTA'])):
        assert _graph_comparison(result, metrics, pd.DataFrame(), new, changed)


@pytest.mark.parametrize('model', ['close_open', 'close_close'])
def test_graph_regeneration_accepts_native_stop_class_default(monkeypatch, model):
    import json
    from types import SimpleNamespace
    import pandas as pd
    import scenarios.BacktestWeb.routes.main_bp as main_bp

    params = dict(execution_model=model, execution_model_version='motor01_native_v1',
                  native_stop_enabled=False, cash=10000., commission=.002,
                  stoploss_percentage_below_close=.1, ema_config_version=3,
                  filtro_fundamental=False)
    result = SimpleNamespace(id=84983, symbol='ZTS', intervalo='1d',
                             fecha_inicio_datos='2023-01-01', fecha_fin_datos='2024-02-29',
                             params_tecnicos=json.dumps(params))
    market = {'ZTS': pd.DataFrame()}
    bt = object()
    monkeypatch.setattr(main_bp, '_load_graph_market_data', lambda *args: market)

    def run_graph(data, strategy, config, symbol, runner, logger):
        assert data is market
        assert config['execution_model'] == model
        assert config['native_stop_enabled'] is False
        assert hasattr(strategy, 'native_stop_enabled')
        return bt, {}, pd.DataFrame(), {}, None

    monkeypatch.setattr(main_bp, '_run_graph_backtest', run_graph)
    monkeypatch.setattr(main_bp, '_graph_comparison', lambda *args: [])
    monkeypatch.setattr(main_bp, '_render_native_backtest_html', lambda *args: '<html>graph</html>')
    html, notice = main_bp._regenerate_graph_html_on_demand(result, 'admin')
    assert html == '<html>graph</html>'
    assert 'recalculado' in notice
    assert 'Indicadores técnicos: contraste no verificable por completo (0/5 valores contrastados)' in notice
    assert json.loads(result.params_tecnicos) == params



@pytest.mark.parametrize('case, expected, compared', [
    ('match', 'coinciden', 5),
    ('different', 'discrepancias', 5),
    ('missing', 'contraste no verificable por completo', 0),
    ('legacy', 'contraste no verificable por completo', 0),
    ('partial', 'contraste no verificable por completo', 4),
    ('mixed', 'discrepancias', 2),
    ('date', 'contraste no verificable por completo', 0),
    ('economic', 'coinciden', 5),
])
def test_graph_regeneration_notifies_indicator_comparison(monkeypatch, case, expected, compared):
    import copy
    import json
    from types import SimpleNamespace
    import pandas as pd
    import scenarios.BacktestWeb.routes.main_bp as main_bp
    from trading_engine.core.execution_model import EXECUTION_STATE_SCHEMA
    from trading_engine.core.history_indicators import HISTORY_INDICATORS_KEY, capture_history_indicators

    prices = [100, 100, 100] if case == 'partial' else [100] * 5
    close = pd.Series(prices, index=pd.date_range('2026-12-24', periods=len(prices), freq='h'))
    original = capture_history_indicators(close, 1, 2)
    regenerated = dict(original)
    if case == 'different':
        regenerated.update(momentum=1., momentum_difference_pp=1.)
    elif case == 'mixed':
        regenerated.update(momentum=1., momentum_ema=None,
                           momentum_ema_change_pp=None, momentum_difference_pp=None)
    elif case == 'date':
        regenerated['as_of'] = '2026-12-24T05:00:00'
    elif case == 'missing':
        regenerated = None

    historical_state = dict(schema_version=EXECUTION_STATE_SCHEMA, scope='simulated',
                            capital_scope='per_symbol', execution_model='close_open',
                            execution_model_version='motor01_native_v1',
                            open_positions=[], pending_signals=[], as_of=original['as_of'])
    state = dict(historical_state, as_of=regenerated['as_of'] if regenerated else original['as_of'])
    params = dict(execution_model='close_open', execution_model_version='motor01_native_v1',
                  native_stop_enabled=False, cash=10000., commission=.002,
                  stoploss_percentage_below_close=.1, ema_config_version=3,
                  filtro_fundamental=False, momentum_period=1, momentum_ema_period=2,
                  _execution_state=historical_state)
    if case != 'legacy':
        params[HISTORY_INDICATORS_KEY] = original

    result = SimpleNamespace(id=84983, symbol='ZTS', intervalo='1h',
                             fecha_inicio_datos='2026-12-24', fecha_fin_datos='2026-12-24',
                             params_tecnicos=json.dumps(params))
    before = copy.deepcopy((result.params_tecnicos, regenerated, state))
    market = {'ZTS': pd.DataFrame()}
    bt, journal = object(), pd.DataFrame()
    monkeypatch.setattr(main_bp, '_load_graph_market_data', lambda *args: market)

    def run_graph(data, strategy, config, symbol, runner, logger):
        assert data is market
        assert symbol == 'ZTS'
        assert HISTORY_INDICATORS_KEY not in config and '_execution_state' not in config
        return bt, {}, journal, state, regenerated

    monkeypatch.setattr(main_bp, '_run_graph_backtest', run_graph)
    monkeypatch.setattr(main_bp, '_graph_comparison',
                        lambda *args: ['Discrepancia economica de prueba'] if case == 'economic' else [])
    monkeypatch.setattr(main_bp, '_render_native_backtest_html',
                        lambda obj, id_: '<html>graph</html>' if obj is bt else None)
    html, notice = main_bp._regenerate_graph_html_on_demand(result, 'admin')
    assert html == '<html>graph</html>'
    assert 'No constituye una instantanea original' in notice
    assert f'Indicadores técnicos: {expected} ({compared}/5 valores contrastados)' in notice
    if case == 'economic':
        assert 'Discrepancia economica de prueba' in notice
        assert 'Coinciden las metricas' not in notice
    else:
        assert 'Coinciden las metricas' in notice
    if case in ('different', 'mixed'):
        assert 'MOM (%): SQL=0.0, recalculado=1.0' in notice
    if case in ('missing', 'legacy', 'partial', 'mixed', 'date'):
        assert 'No verificables:' in notice
    if case == 'partial':
        assert 'Sin discrepancias entre los valores comparables' in notice
    if case == 'date':
        assert 'Velas finales diferentes:' in notice
    assert (result.params_tecnicos, regenerated, state) == before
