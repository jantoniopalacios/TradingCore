"""SQL aislado en memoria. No toca PostgreSQL, proveedores ni SMTP."""
import json
import pytest
from flask import Flask

from scenarios.BacktestWeb.database import db, Usuario, ResultadoBacktest, Trade
from scenarios.BacktestWeb.history_email import load_tracking_rows


def test_tracking_reads_only_saved_ids_and_last_buy_sell():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    db.init_app(app)
    with app.app_context():
        db.create_all()
        owner = Usuario(username='owner', password='test')
        other = Usuario(username='other', password='test')
        db.session.add_all([owner, other])
        db.session.flush()
        model = dict(execution_model='close_open', execution_model_version='motor01_native_v1')
        state = dict(model, schema_version=1, scope='simulated', capital_scope='per_symbol',
                     last_close=100, as_of='2026-12-29T00:00:00',
                     open_positions=[dict(size=2, stop=90)], pending_signals=[dict(Tipo='VENTA')])
        params = json.dumps(dict(model, _execution_state=state))
        def add(user, batch, symbol):
            result = ResultadoBacktest(usuario_id=user.id, id_estrategia=batch, symbol=symbol,
                                        intervalo='1d', total_trades=0, params_tecnicos=params)
            db.session.add(result)
            db.session.flush()
            return result.id
        z = add(owner, 5, 'Z')
        a = add(owner, 5, 'A')
        old = add(owner, 4, 'OLD')
        foreign = add(other, 5, 'FOREIGN')
        for kind, day in [('COMPRA', 20), ('ACT_SL', 29)]:
            db.session.add(Trade(backtest_id=a, tipo=kind, fecha=f'2026-12-{day} 00:00:00'))
        db.session.commit()
        rows = load_tracking_rows(owner.id, [z, a])
        assert [row['values']['symbol'] for _, row in rows] == ['A', 'Z']
        assert rows[0][1]['values']['last_change'] == '2026-12-20 00:00:00'
        assert rows[0][1]['values']['stop_loss'] == 90
        assert rows[0][1]['pending_signals'] == ['VENTA']
        assert rows[1][1]['values']['last_change'] is None
        for ids in ([a, foreign], [a, old], [a, 999999], [a, a], []):
            with pytest.raises(ValueError):
                load_tracking_rows(owner.id, ids)
        assert ResultadoBacktest.query.count() == 4
        assert Trade.query.count() == 2
