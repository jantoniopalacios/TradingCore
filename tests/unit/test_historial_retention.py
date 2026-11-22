from datetime import datetime, timedelta

import pytest

from scenarios.BacktestWeb.historial_retention import (
    RETENCION_AUTOMATICA_ACTIVA,
    retencion_autorizada,
    seleccionar_tandas_obsoletas,
    validar_limite,
)


@pytest.mark.parametrize("n", range(1, 11))
def test_limites_admitidos(n):
    assert validar_limite(str(n)) == n


@pytest.mark.parametrize("valor", [0, 11, "1.5", "", None, True, False, -1])
def test_limites_invalidos(valor):
    with pytest.raises(ValueError):
        validar_limite(valor)


def test_conserva_solo_las_ultimas_por_fecha():
    hoy = datetime(2026, 11, 20)
    tandas = [(10, hoy - timedelta(days=2)), (20, hoy), (30, hoy - timedelta(days=1))]
    assert seleccionar_tandas_obsoletas(tandas, 2, 20) == [10]


def test_solo_conserva_las_mas_recientes_aunque_la_actual_sea_antigua():
    hoy = datetime(2026, 11, 20)
    tandas = [(10, hoy - timedelta(days=2)), (20, hoy), (30, hoy - timedelta(days=1))]
    assert seleccionar_tandas_obsoletas(tandas, 1, 10) == [30, 10]


def test_empate_resuelto_por_id():
    hoy = datetime(2026, 11, 20)
    assert seleccionar_tandas_obsoletas([(1, hoy), (2, hoy), (3, hoy)], 2, 3) == [1]


def test_rechaza_lista_invalida():
    hoy = datetime(2026, 11, 20)
    with pytest.raises(ValueError):
        seleccionar_tandas_obsoletas([(1, hoy)], 1, 2)
    with pytest.raises(ValueError):
        seleccionar_tandas_obsoletas([(1, hoy), (1, hoy)], 1, 1)
    with pytest.raises(ValueError):
        seleccionar_tandas_obsoletas([(1, None)], 1, 1)


def test_activacion_solo_con_consentimiento():
    assert RETENCION_AUTOMATICA_ACTIVA is True
    assert not retencion_autorizada({})
    assert not retencion_autorizada({'tandas_historial_max': 10})
    assert not retencion_autorizada({'historial_retencion_autorizada': 'False'})
    assert not retencion_autorizada({'historial_retencion_autorizada': 1})
    assert retencion_autorizada({'historial_retencion_autorizada': 'True'})
    assert retencion_autorizada({'historial_retencion_autorizada': True})


def test_control_numerico():
    from pathlib import Path
    template = (Path(__file__).resolve().parents[2] / 'scenarios/BacktestWeb/templates/_tab_global.html').read_text(encoding='utf-8')
    assert 'type="number" class="form-control" id="tandas_historial_max"' in template
    assert 'min="1" max="10" step="1"' in template
    assert '<select class="form-select" id="tandas_historial_max"' not in template


def test_borrado_exige_confirmacion():
    from scenarios.BacktestWeb.historial_retention import aplicar_conservacion
    with pytest.raises(RuntimeError, match="desactivada"):
        aplicar_conservacion(1, 5, 10, confirmar=False)

def test_borrado_compartido_existe():
    from scenarios.BacktestWeb.historial_retention import borrar_resultados_en_sesion
    from pathlib import Path
    ruta = Path(__file__).resolve().parents[2] / 'scenarios/BacktestWeb/routes/main_bp.py'
    assert ruta.read_text(encoding='utf8').count('borrar_resultados_en_sesion(') == 2
    assert callable(borrar_resultados_en_sesion)


def test_borrado_compartido_prepara_trades_y_resultados_sin_commit(monkeypatch):
    import sys
    import types
    from scenarios.BacktestWeb.historial_retention import borrar_resultados_en_sesion

    class FakeField:
        def __eq__(self, other):
            return ("backtest_id", other)

    class FakeTrade:
        backtest_id = FakeField()

    fake_db = types.ModuleType('scenarios.BacktestWeb.database')
    fake_db.Trade = FakeTrade
    monkeypatch.setitem(sys.modules, fake_db.__name__, fake_db)

    class FakeQuery:
        def __init__(self, calls):
            self.calls = calls
        def filter(self, value):
            self.calls.append(('filter', value))
            return self
        def delete(self, **kwargs):
            self.calls.append(('delete_trades', kwargs))

    class FakeSession:
        def __init__(self):
            self.calls = []
        def query(self, model):
            assert model is FakeTrade
            return FakeQuery(self.calls)
        def delete(self, row):
            self.calls.append(('delete_result', row.id))
        def commit(self):
            raise AssertionError('El helper no debe hacer commit')

    rows = [types.SimpleNamespace(id=11), types.SimpleNamespace(id=12)]
    session = FakeSession()
    assert borrar_resultados_en_sesion(rows, sesion=session) == rows
    assert [call for call in session.calls if call[0] == 'delete_result'] == [
        ('delete_result', 11), ('delete_result', 12)
    ]
    assert [call for call in session.calls if call[0] == 'filter'] == [
        ('filter', ('backtest_id', 11)), ('filter', ('backtest_id', 12))
    ]
