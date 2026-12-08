"""Pruebas aisladas sin proveedores externos para la compra diagnostica."""
import ast
import datetime as dt
from pathlib import Path
from types import SimpleNamespace

import pytest

from trading_engine.core.execution_journal import ExecutionJournal


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'trading_engine/core/Logica_Trading.py'


def _functions():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8-sig'))
    names = {'check_buy_signal', '_abrir_posicion_inicial_diagnostico'}
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == names
    ns = {'_as_bool': lambda x: str(x).lower() in ('true', '1', 'on'),
          '_build_signal_context': lambda *a, **k: {'test': True}}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), 'exec'), ns)
    return ns


def _strategy(enabled=True):
    calls = []
    state = SimpleNamespace(
        position=False, posicion_inicial_diagnostico=enabled,
        _posicion_inicial_intentada=False,
        buy=lambda **kwargs: calls.append('buy'),
        ticker='SAN.MC',
        data=SimpleNamespace(Close=[100.0], index=[dt.datetime(2026, 11, 23)]),
        stoploss_percentage_below_close=0.1,
        _execution_journal=ExecutionJournal(),
    )
    return state, calls


def test_entrada_diagnostica_no_usa_filtros_y_se_identifica():
    ns = _functions()
    s, calls = _strategy('True')
    ns['check_buy_signal'](s)
    assert calls == ['buy']
    assert s._posicion_inicial_intentada is True
    assert s.my_stop_loss == pytest.approx(90.0)
    assert len(s._execution_journal.entry_signals) == 1
    event = s._execution_journal.entry_signals['TC-1']
    assert 'POSICION_INICIAL' in event['Descripcion']
    assert 'Precio_Entrada' not in event


def test_entrada_inicial_no_se_repite_despues_de_cerrar():
    ns = _functions()
    s, calls = _strategy(True)
    ns['check_buy_signal'](s)
    ns['_actualizar_estados_indicadores'] = lambda s: (_ for _ in ()).throw(RuntimeError('logica ordinaria'))
    with pytest.raises(RuntimeError, match='logica ordinaria'):
        ns['check_buy_signal'](s)
    assert calls == ['buy']


def test_modo_normal_sigue_ruta_ordinaria():
    ns = _functions()
    s, calls = _strategy(False)
    ns['_actualizar_estados_indicadores'] = lambda s: (_ for _ in ()).throw(RuntimeError('logica ordinaria'))
    with pytest.raises(RuntimeError, match='logica ordinaria'):
        ns['check_buy_signal'](s)
    assert not calls
    assert not s._posicion_inicial_intentada


def test_no_compra_si_ya_hay_posicion():
    ns = _functions()
    s, calls = _strategy(True)
    s.position = True
    ns['check_buy_signal'](s)
    assert not calls


def test_control_persistente_en_plantilla_y_configuracion():
    symbols = (ROOT / 'scenarios/BacktestWeb/templates/_tab_symbols.html').read_text(encoding='utf-8-sig')
    routes = (ROOT / 'scenarios/BacktestWeb/routes/main_bp.py').read_text(encoding='utf-8-sig')
    config = (ROOT / 'scenarios/BacktestWeb/configuracion.py').read_text(encoding='utf-8-sig')
    system = (ROOT / 'scenarios/BacktestWeb/estrategia_system.py').read_text(encoding='utf-8-sig')
    name = 'posicion_inicial_diagnostico'
    assert f'name="{name}"' in symbols
    assert name in routes and name in config and name in system
    assert 'posicion_inicial_diagnostico = False' in system
