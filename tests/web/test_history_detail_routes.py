"""Permisos y lectura de fragmentos sin regeneracion de graficos."""
import json
import pytest
from scenarios.BacktestWeb.database import db, Usuario, ResultadoBacktest, Trade
from trading_engine.core.history_metrics import HISTORY_METRICS_KEY, capture_history_metrics


@pytest.fixture
def detail_client(monkeypatch):
    import scenarios.BacktestWeb.app as app_module
    monkeypatch.setattr(app_module, 'DB_URI', 'sqlite:///:memory:')
    monkeypatch.setattr(app_module, 'ENGINE_OPTIONS', {})
    app = app_module.create_app()
    app.config['TESTING'] = True
    with app.app_context():
        owner = Usuario(username='detail_owner', password='test')
        other = Usuario(username='detail_other', password='test')
        if Usuario.query.filter_by(username='admin').first() is None:
            db.session.add(Usuario(username='admin', password='test'))
        db.session.add_all([owner, other])
        db.session.flush()
        model = dict(execution_model='close_open', execution_model_version='motor01_native_v1')
        state = dict(model, schema_version=1, scope='simulated', capital_scope='per_symbol',
                     cash_initial=1000, equity_final=1038, closed_trades=1, last_close=104,
                     as_of='2026-01-04T00:00:00', open_positions=[], pending_signals=[])
        params = dict(model, _execution_state=state, ema_active=True, custom='<img src=x onerror=alert(1)>')
        params[HISTORY_METRICS_KEY] = capture_history_metrics({'Return [%]': 3.8, 'Buy & Hold Return [%]': 4})
        result = ResultadoBacktest(usuario_id=owner.id, id_estrategia=9, symbol='TEST',
            total_trades=1, cash_inicial=1000, intervalo='1d', params_tecnicos=json.dumps(params))
        legacy = ResultadoBacktest(usuario_id=owner.id, id_estrategia=8, symbol='OLD', total_trades=0)
        db.session.add_all([result, legacy])
        db.session.flush()
        for kind, day, size in [('COMPRA', 1, 10), ('ACT_SL', 2, None), ('VENTA', 4, -10)]:
            execution = dict(model=model['execution_model'], model_version=model['execution_model_version'],
                             status='stop_update' if kind == 'ACT_SL' else 'executed', size=size,
                             commission_total=2 if kind == 'VENTA' else None)
            db.session.add(Trade(backtest_id=result.id, tipo=kind, fecha=f'2026-01-0{day}',
                precio_entrada=100, precio_salida=104 if kind == 'VENTA' else None,
                pnl_absoluto=38 if kind == 'VENTA' else None, retorno_pct=3.8 if kind == 'VENTA' else None,
                signal_context=json.dumps(dict(trade_tag='TC-1', execution=execution,
                                              trigger='<script>alert(1)</script>'))))
        db.session.commit()
        yield app.test_client(), result.id, legacy.id


@pytest.mark.parametrize('username,status', [(None,401), ('detail_other',403), ('missing',403),
                                            ('detail_owner',200), ('admin',200)])
def test_detail_access(detail_client, username, status):
    client, result_id, _ = detail_client
    if username:
        with client.session_transaction() as session:
            session.update(logged_in=True, user_mode=username)
    for path in (f'/history_detail/{result_id}', f'/history_detail/{result_id}/operations',
                 f'/history_detail/{result_id}/journal', f'/get_strategy_params/{result_id}'):
        assert client.get(path).status_code == status


def test_detail_tabs_and_legacy(detail_client):
    client, result_id, old_id = detail_client
    with client.session_transaction() as session:
        session.update(logged_in=True, user_mode='detail_owner')
    response = client.get(f'/history_detail/{result_id}')
    page = response.get_data(as_text=True)
    assert response.headers['Cache-Control'] == 'no-store'
    assert all(tab in page for tab in ('Resumen', 'Operaciones', 'Posición final', 'Diario', 'Configuración'))
    assert '38.00' in page and '1 000.00' in page and 'target="_blank" rel="noopener"' in page
    assert 'data-history-kind=' not in page
    assert '<img src=x' not in page and '&lt;img' in page
    assert '_history_metrics' not in client.get(f'/get_strategy_params/{result_id}').get_json()
    operations = client.get(f'/history_detail/{result_id}/operations').get_data(as_text=True)
    assert '1 cambio de SL' in operations and 'Cerrada' in operations
    assert 'Último SL' in operations and '3 días' in operations
    journal = client.get(f'/history_detail/{result_id}/journal').get_data(as_text=True)
    assert journal.count('data-history-kind=') == 3 and '<script>alert(1)</script>' not in journal
    assert journal.count('data-context-toggle') == 3 and journal.count('class="history-context-row" hidden') == 3
    assert 'JSON completo' in journal
    assert 'Histórico sin instantánea' in client.get(f'/history_detail/{old_id}').get_data(as_text=True)
    assert client.get('/history_detail/999999').status_code == 404
    assert client.get(f'/history_detail/{result_id}/invalid').status_code == 404
