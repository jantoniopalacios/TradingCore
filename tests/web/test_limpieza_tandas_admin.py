"""Regresion del borrado administrativo por fecha: tandas completas."""
from datetime import datetime

import pytest

from scenarios.BacktestWeb.app import create_app
from scenarios.BacktestWeb.database import db, ResultadoBacktest, Trade, Usuario


@pytest.fixture
def client_historial(monkeypatch):
    import scenarios.BacktestWeb.app as app_module
    import scenarios.BacktestWeb.routes.main_bp as routes_module

    monkeypatch.setattr(app_module, "DB_URI", "sqlite:///:memory:")
    monkeypatch.setattr(app_module, "ENGINE_OPTIONS", {})
    monkeypatch.setattr(routes_module, "_remove_graph_artifacts_for_result", lambda result: None)

    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as client, app.app_context():
        db.create_all()
        db.session.add_all([
            Usuario(id=1, username="admin", password="test"),
            Usuario(id=2, username="otro", password="test"),
        ])
        db.session.flush()

        casos = [
            # Tanda antigua: una fila previa y otra posterior al corte.
            (1, 10, "AAPL", datetime(2026, 11, 21, 23, 59, 59)),
            (1, 10, "MSFT", datetime(2026, 11, 22, 0, 0, 1)),
            # Tanda plenamente anterior: debe desaparecer por completo.
            (1, 9, "NVDA", datetime(2026, 11, 20, 10)),
            (1, 9, "GOOG", datetime(2026, 11, 20, 10, 1)),
            # Otro usuario no debe verse afectado.
            (2, 9, "AMZN", datetime(2026, 11, 19, 10)),
        ]
        for usuario_id, tanda_id, symbol, fecha in casos:
            r = ResultadoBacktest(usuario_id=usuario_id, id_estrategia=tanda_id,
                                  symbol=symbol, fecha_ejecucion=fecha)
            db.session.add(r)
            db.session.flush()
            db.session.add(Trade(backtest_id=r.id, tipo="BUY"))
        db.session.commit()
        with client.session_transaction() as sess:
            sess["logged_in"] = True
            sess["user_mode"] = "admin"
        yield client
        db.session.remove()
        db.drop_all()


def test_limpieza_por_fecha_no_fragmenta_tanda_y_respeta_usuario(client_historial):
    response = client_historial.post('/limpiar_datos_admin', json={
        'usuario_id': 1, 'fecha_limite': '2026-11-22',
    })
    assert response.status_code == 200
    body = response.get_json()
    assert body['success'] is True
    assert '1 tandas' in body['message']
    assert '2 operaciones' in body['message']

    resultados = ResultadoBacktest.query.order_by(ResultadoBacktest.usuario_id,
                                                   ResultadoBacktest.id_estrategia).all()
    assert [(r.usuario_id, r.id_estrategia, r.symbol) for r in resultados] == [
        (1, 10, 'AAPL'), (1, 10, 'MSFT'), (2, 9, 'AMZN'),
    ]
    assert Trade.query.count() == 3
    assert all(t.backtest_id in {r.id for r in resultados} for t in Trade.query.all())
