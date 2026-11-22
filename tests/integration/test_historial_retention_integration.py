"""Solo SQLite temporal; nunca usa la base PostgreSQL real."""
from datetime import datetime, timedelta

import pytest

flask = pytest.importorskip('flask')
pytest.importorskip('flask_sqlalchemy')

from scenarios.BacktestWeb.database import db, ResultadoBacktest, Trade, Usuario
import scenarios.BacktestWeb.historial_retention as retention


@pytest.fixture
def history_db(monkeypatch):
    app = flask.Flask(__name__)
    app.config.update(SQLALCHEMY_DATABASE_URI='sqlite:///:memory:', SQLALCHEMY_TRACK_MODIFICATIONS=False)
    db.init_app(app)
    with app.app_context():
        db.create_all()
        db.session.add_all([
            Usuario(id=1, username='uno', password='test'),
            Usuario(id=2, username='dos', password='test'),
        ])
        base = datetime(2026, 11, 20, 10)
        for user_id in (1, 2):
            for tanda_id in (1, 2, 3, 4):
                for symbol in ('AAPL', 'MSFT'):
                    result = ResultadoBacktest(
                        usuario_id=user_id, id_estrategia=tanda_id,
                        symbol=symbol, fecha_ejecucion=base + timedelta(minutes=tanda_id),
                    )
                    db.session.add(result)
                    db.session.flush()
                    db.session.add(Trade(backtest_id=result.id, tipo='BUY'))
        db.session.commit()
        monkeypatch.setattr(retention, 'RETENCION_AUTOMATICA_ACTIVA', True)
        # No eliminar archivos reales: comprobar solo SQL en la prueba.
        from scenarios.BacktestWeb.routes import graph_cache
        monkeypatch.setattr(graph_cache, '_remove_graph_artifacts_for_result', lambda result: None)
        yield
        db.session.remove()
        db.drop_all()


def test_retencion_borra_tandas_completas_y_trades_solo_de_su_usuario(history_db):
    assert retention.aplicar_conservacion(1, 4, 2, confirmar=True) == [2, 1]
    assert {r.id_estrategia for r in ResultadoBacktest.query.filter_by(usuario_id=1)} == {3, 4}
    assert {r.id_estrategia for r in ResultadoBacktest.query.filter_by(usuario_id=2)} == {1, 2, 3, 4}
    remaining = db.session.query(Trade, ResultadoBacktest).join(
        ResultadoBacktest, Trade.backtest_id == ResultadoBacktest.id
    ).all()
    assert len(remaining) == 12
    assert all(result.usuario_id == 2 or result.id_estrategia >= 3 for _, result in remaining)


def test_fallo_en_preparacion_no_borra_nada(history_db, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError('fallo simulado')
    monkeypatch.setattr(retention, 'borrar_resultados_en_sesion', fail)
    with pytest.raises(RuntimeError, match='fallo simulado'):
        retention.aplicar_conservacion(1, 4, 2, confirmar=True)
    assert ResultadoBacktest.query.count() == 16
    assert Trade.query.count() == 16
