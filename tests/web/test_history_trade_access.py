import pytest

from scenarios.BacktestWeb.database import db, Usuario, ResultadoBacktest, Trade


@pytest.fixture
def history_client(monkeypatch):
    import scenarios.BacktestWeb.app as app_module

    monkeypatch.setattr(app_module, 'DB_URI', 'sqlite:///:memory:')
    monkeypatch.setattr(app_module, 'ENGINE_OPTIONS', {})
    app = app_module.create_app()
    app.config['TESTING'] = True
    with app.app_context():
        owner = Usuario(username='hist_owner', password='test')
        other = Usuario(username='hist_other', password='test')
        admin = Usuario.query.filter_by(username='admin').first()
        if admin is None:
            db.session.add(Usuario(username='admin', password='test'))
        db.session.add_all([owner, other])
        db.session.flush()
        result = ResultadoBacktest(usuario_id=owner.id, id_estrategia=1, symbol='TEST')
        empty = ResultadoBacktest(usuario_id=owner.id, id_estrategia=2, symbol='TEST')
        db.session.add_all([result, empty])
        db.session.flush()
        for date, kind in [('2026-01-03', 'VENTA'), ('2026-01-01', 'COMPRA'), ('2026-01-01', 'ACT_SL')]:
            db.session.add(Trade(backtest_id=result.id, fecha=date, tipo=kind))
        db.session.commit()
        yield app.test_client(), result.id, empty.id


@pytest.mark.parametrize('username,status', [(None,401), ('hist_other',403), ('missing',403), ('hist_owner',200), ('admin',200)])
def test_history_trade_access(history_client, username, status):
    client, result_id, _ = history_client
    if username:
        with client.session_transaction() as session:
            session.update(logged_in=True, user_mode=username)
    response = client.get(f'/get_trades/{result_id}')
    assert response.status_code == status
    if status == 200:
        assert [row['tipo'] for row in response.get_json()] == ['COMPRA', 'ACT_SL', 'VENTA']
    else:
        assert response.get_json() == []


def test_history_missing_and_empty(history_client):
    client, _, empty_id = history_client
    with client.session_transaction() as session:
        session.update(logged_in=True, user_mode='hist_owner')
    assert client.get('/get_trades/999999').status_code == 404
    response = client.get(f'/get_trades/{empty_id}')
    assert response.status_code == 200
    assert response.get_json() == []
