"""FUND-01A.3: conservar ambos CSV y anadir fundamentales al final."""
import csv
import importlib
import io
import json

import pytest
from flask import Flask

from scenarios.BacktestWeb.database import db, ResultadoBacktest, Trade, Usuario

routes = importlib.import_module("scenarios.BacktestWeb.routes.main_bp")
INDIVIDUAL = ["Usuario", "Tanda", "Activo", "Tipo", "Fecha", "Entrada", "Salida",
              "PnL_Abs", "Retorno_Pct", "Trigger", "Signal_Context"]
GLOBAL = ["Usuario Propietario", "ID Tanda", *INDIVIDUAL[2:]]
PARAMS = ["filtro_fundamental", "nested", "rsi"]
CSV_COLUMNS = [
    "EPS_Diluido", "LTM_EPS", "LTM_EPS_Pct", "PER", "PER_M5Y",
    "PER_vs_M5Y_Pct", "MoS", "Full_Ratio", "Fund_Fecha_Publicacion",
    "Fund_Proveedor", "Fund_Antiguedad_Dias", "Fund_Estado",
    "Fund_Observaciones", "Fund_Precio_Referencia", "Fund_Fecha_Precio",
]
MOM_COLUMNS = ["Momentum", "Momentum_EMA", "Momentum_Diferencia", "Momentum_Variacion",
               "Momentum_EMA_Variacion", "Momentum_Periodo", "Momentum_EMA_Periodo",
               "Momentum_Fecha_Referencia", "Momentum_Origen"]
DAY = "2025-06-15"
SIGNAL = '{"trigger":"RSI; prueba", "nota":"señal"}'


@pytest.fixture
def export_client(monkeypatch, tmp_path):
    root = tmp_path / "Data_Files"
    fundamental = root / "Fundamentals"
    fundamental.mkdir(parents=True)
    eps = fundamental / "AAPL.csv"
    eps.write_text(
        "symbol;fiscal_date;reported_date;metric;value;provider;source_type;updated_at\n"
        "AAPL;2025-03-31;2025-04-30;diluted_eps;2;alpha_vantage;earnings_reported_eps;2026-01-01\n"
        "AAPL;2025-06-30;2025-07-30;diluted_eps;99;alpha_vantage;earnings_reported_eps;2026-01-01\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(routes, "DATA_FILES_BASE_PATH", root)
    instances = []
    actual = routes.TradeEnricher

    def factory(*args, **kwargs):
        instance = actual(*args, **kwargs)
        instances.append(instance)
        return instance

    monkeypatch.setattr(routes, "TradeEnricher", factory)
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY="test-only", SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
                      SQLALCHEMY_TRACK_MODIFICATIONS=False)
    db.init_app(app)
    app.register_blueprint(routes.main_bp)
    with app.app_context(), app.test_client() as client:
        db.create_all()
        db.session.add_all([Usuario(id=1, username="admin", password="test"),
                            Usuario(id=2, username="alice", password="test"),
                            Usuario(id=3, username="bob", password="test")])
        db.session.flush()
        for uid, symbol, params in [(2, "AAPL", {"rsi": 30, "filtro_fundamental": False, "nested": {"x": "ñ"}}),
                                    (3, "MSFT", {"rsi": 50}), (1, "ZZZ", {})]:
            bt = ResultadoBacktest(usuario_id=uid, id_estrategia=7, symbol=symbol,
                                   params_tecnicos=json.dumps(params))
            db.session.add(bt)
            db.session.flush()
            db.session.add(Trade(backtest_id=bt.id, tipo="COMPRA", fecha=DAY,
                                 precio_entrada=100, signal_context=SIGNAL))
            if uid == 2:
                db.session.add(Trade(backtest_id=bt.id, tipo="VENTA", fecha=DAY,
                                     precio_entrada=100, precio_salida=105,
                                     pnl_absoluto=5, retorno_pct=5, signal_context="invalid json"))
        db.session.commit()
        before = eps.read_bytes()
        yield client, instances
        assert eps.read_bytes() == before
        assert Trade.query.count() == 4
        db.session.remove()
        db.drop_all()


def login(client, user):
    with client.session_transaction() as sess:
        sess.clear()
        if user is not None:
            sess.update(logged_in=True, user_mode=user)


def rows(response, filename):
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert response.headers["Content-disposition"] == f"attachment; filename={filename}"
    return list(csv.reader(io.StringIO(response.get_data(as_text=True)), delimiter=";"))


@pytest.mark.parametrize("url,user,status", [
    ("/export_tanda/7", None, 401),
    ("/export_todo_admin", None, 401),
    ("/export_todo_admin", "alice", 403),
    ("/export_tanda/7?usuario_id=3", "alice", 403),
    ("/export_tanda/7?usuario_id=999", "admin", 404),
    ("/export_tanda/7", "missing", 404),
])
def test_permissions_before_enrichment(export_client, url, user, status):
    client, instances = export_client
    login(client, user)
    assert client.get(url).status_code == status
    assert not instances


def test_individual_preserves_original_values_and_enriches_both_sides(export_client):
    client, instances = export_client
    login(client, "alice")
    header, *data = rows(client.get("/export_tanda/7"), "Mi_Tanda_7.csv")
    assert header == INDIVIDUAL + CSV_COLUMNS + MOM_COLUMNS
    assert len(header) == 35
    assert len(data) == 2
    by_side = {r[3]: r for r in data}
    assert by_side["COMPRA"][:11] == ["alice", "7", "AAPL", "COMPRA", DAY, "100.0", "", "", "", "RSI; prueba", SIGNAL]
    assert by_side["VENTA"][:11] == ["alice", "7", "AAPL", "VENTA", DAY, "100.0", "105.0", "5.0", "5.0", "", "invalid json"]
    for r in data:
        assert len(r) == len(header)
        d = dict(zip(header, r))
        assert d["EPS_Diluido"] == "2.0"
        assert d["Momentum_Origen"] == "NO_DISPONIBLE"
        assert d["Momentum"] == ""
        assert d["Fund_Fecha_Publicacion"] == "2025-04-30"
        assert d["Fund_Estado"] == "RECONSTRUIDO_PARCIAL"
        assert d["PER"] == ""
        assert d["Fund_Proveedor"] == "alpha_vantage"
        assert d["Fund_Antiguedad_Dias"] == "46"
        assert "VERSION_HISTORICA_EPS_NO_ACREDITADA" in d["Fund_Observaciones"]
        assert d["Fund_Precio_Referencia"] == d["Fund_Fecha_Precio"] == ""
        assert "Fund_Contexto" not in d
    assert len(instances) == 1
    assert len(instances[0]._results) == 1
    internal = instances[0].enrich("AAPL", DAY)
    assert list(internal) == CSV_COLUMNS
    assert "Fund_Contexto" not in internal


def test_individual_isolation_admin_and_new_instance(export_client):
    client, instances = export_client
    login(client, "bob")
    header, *data = rows(client.get("/export_tanda/7"), "Mi_Tanda_7.csv")
    assert len(data) == 1 and data[0][:3] == ["bob", "7", "MSFT"]
    assert data[0][header.index("Fund_Estado")] == "SIN_DATOS"
    login(client, "admin")
    _, *data = rows(client.get("/export_tanda/7?usuario_id=2"), "Mi_Tanda_7.csv")
    assert len(data) == 2 and all(r[:3] == ["admin", "7", "AAPL"] for r in data)
    assert len(instances) == 2 and instances[0] is not instances[1]


def test_empty_individual(export_client):
    client, _ = export_client
    login(client, "alice")
    assert rows(client.get("/export_tanda/999"), "Mi_Tanda_999.csv") == [INDIVIDUAL + CSV_COLUMNS + MOM_COLUMNS]


def test_global_keeps_dynamic_parameters_and_all_users(export_client):
    client, instances = export_client
    login(client, "admin")
    header, *data = rows(client.get("/export_todo_admin"), "HISTORIAL_GLOBAL_SISTEMA.csv")
    assert header == GLOBAL + PARAMS + CSV_COLUMNS + MOM_COLUMNS
    assert len(data) == 4
    assert all(len(r) == len(header) for r in data)
    assert {r[0] for r in data} == {"alice", "bob", "admin"}
    for r in data:
        d = dict(zip(header, r))
        if d["Usuario Propietario"] == "alice":
            assert r[11:14] == ["False", '{"x": "ñ"}', "30"]
            assert d["EPS_Diluido"] == "2.0"
        else:
            assert d["EPS_Diluido"] == ""
            assert d["Fund_Estado"] == "SIN_DATOS"
    assert len(instances) == 1
    assert len(instances[0]._results) == 3


def test_empty_global(export_client):
    client, _ = export_client
    login(client, "admin")
    Trade.query.delete()
    db.session.flush()
    try:
        assert rows(client.get("/export_todo_admin"), "HISTORIAL_GLOBAL_SISTEMA.csv") == [GLOBAL + CSV_COLUMNS + MOM_COLUMNS]
    finally:
        db.session.rollback()


def test_execution_state_export_is_read_only_and_isolated(export_client):
    client, instances = export_client
    login(client, 'alice')
    bt = ResultadoBacktest.query.filter_by(usuario_id=2, symbol='AAPL').one()
    params = json.loads(bt.params_tecnicos)
    params.update(execution_model='close_open', execution_model_version='motor01_native_v1')
    params['_execution_state'] = {
        'schema_version': 1, 'scope': 'simulated', 'capital_scope': 'per_symbol',
        'execution_model': 'close_open', 'execution_model_version': 'motor01_native_v1',
        'open_positions': [{'tag': 'TC-1', 'size': 99, 'stop': 95}], 'pending_signals': [],
    }
    from trading_engine.core.history_metrics import capture_history_metrics
    params['_history_metrics'] = capture_history_metrics({'Buy & Hold Return [%]': 2.5})
    params['_history_indicators'] = {'schema_version': 1}
    bt.params_tecnicos = json.dumps(params)
    db.session.commit()
    before = bt.params_tecnicos
    response = client.get('/export_tanda/7?estado=1')
    assert response.status_code == 200 and response.is_json
    assert response.headers['Content-disposition'] == 'attachment; filename=Estado_Tanda_7.json'
    data = response.get_json()
    assert data['usuario_propietario'] == 'alice'
    assert len(data['results']) == 1
    assert data['results'][0]['execution_state'] == params['_execution_state']
    assert bt.params_tecnicos == before
    assert not instances
    assert client.get('/export_tanda/7?estado=1&usuario_id=3').status_code == 403
    assert client.get('/export_tanda/999?estado=1').status_code == 404
    login(client, 'bob')
    data = client.get('/export_tanda/7?estado=1').get_json()
    assert data['results'][0]['symbol'] == 'MSFT'
    assert data['results'][0]['execution_state'] is None
    login(client, 'admin')
    data = client.get('/export_tanda/7?estado=1&usuario_id=2').get_json()
    assert data['usuario_propietario'] == 'alice'
    header, *_ = rows(client.get('/export_todo_admin'), 'HISTORIAL_GLOBAL_SISTEMA.csv')
    assert '_execution_state' not in header
    assert '_history_metrics' not in header
    assert '_history_indicators' not in header
    assert 'execution_model' in header and 'execution_model_version' in header
