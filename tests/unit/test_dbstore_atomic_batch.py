"""Pruebas aisladas de transaccion de tanda, sin PostgreSQL ni datos externos."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest


class FakeSession:
    def __init__(self, fail_commit=False):
        self.added = []
        self.commits = 0
        self.rollbacks = 0
        self.fail_commit = fail_commit
        self.next_id = 1

    def add(self, obj):
        self.added.append(obj)

    def flush(self):
        for item in self.added:
            if isinstance(item, FakeResult) and getattr(item, 'id', None) is None:
                item.id = self.next_id
                self.next_id += 1

    def commit(self):
        self.commits += 1
        if self.fail_commit:
            raise RuntimeError('fallo en commit')

    def rollback(self):
        self.rollbacks += 1
        self.added.clear()


class FakeResult:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.id = None


class FakeTrade:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


@pytest.fixture
def dbstore(monkeypatch):
    session = FakeSession()
    fake_database = ModuleType('scenarios.BacktestWeb.database')
    fake_database.db = SimpleNamespace(session=session)
    fake_database.ResultadoBacktest = FakeResult
    fake_database.Trade = FakeTrade
    monkeypatch.setitem(sys.modules, 'scenarios.BacktestWeb.database', fake_database)

    path = Path(__file__).resolve().parents[2] / 'scenarios/BacktestWeb/DBStore.py'
    spec = importlib.util.spec_from_file_location('scenarios.BacktestWeb._dbstore_atomic_test', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, session


def entry(symbol):
    return {
        'user_id': 1,
        'stats': {'Symbol': symbol, 'Return [%]': 5},
        'config_dict': {'tanda_id': 10, 'start_date': '2026-01-01', 'end_date': '2026-06-01'},
        'trades_df': None,
    }


def test_batch_confirma_una_vez_para_dos_resultados(dbstore):
    module, session = dbstore
    ids = module.save_backtest_batch([entry('AAPL'), entry('MSFT')])
    assert ids == [1, 2]
    assert session.commits == 1
    assert session.rollbacks == 0
    assert [x.symbol for x in session.added if isinstance(x, FakeResult)] == ['AAPL', 'MSFT']


def test_batch_rechaza_vacio(dbstore):
    module, session = dbstore
    with pytest.raises(ValueError, match='vacia'):
        module.save_backtest_batch([])
    assert session.commits == 0


def test_batch_revierte_si_falla_segundo_resultado(dbstore, monkeypatch):
    module, session = dbstore
    original = module.save_backtest_run

    def fail_second(**kwargs):
        if kwargs['stats']['Symbol'] == 'MSFT':
            raise RuntimeError('fallo simulado en segundo activo')
        return original(**kwargs)

    monkeypatch.setattr(module, 'save_backtest_run', fail_second)
    with pytest.raises(RuntimeError, match='segundo activo'):
        module.save_backtest_batch([entry('AAPL'), entry('MSFT')])
    assert session.commits == 0
    assert session.rollbacks == 1
    assert session.added == []


def test_batch_revierte_si_falla_commit(dbstore):
    module, session = dbstore
    session.fail_commit = True
    with pytest.raises(RuntimeError, match='commit'):
        module.save_backtest_batch([entry('AAPL')])
    assert session.commits == 1
    assert session.rollbacks == 1
    assert session.added == []


def test_guardado_individual_conserva_commit_por_defecto(dbstore):
    module, session = dbstore
    module.save_backtest_run(**entry('AAPL'))
    assert session.commits == 1


def test_guardado_individual_aplazado_no_confirma(dbstore):
    module, session = dbstore
    module.save_backtest_run(**entry('AAPL'), commit=False)
    assert session.commits == 0


def test_orquestador_usa_guardado_atomico():
    source = (Path(__file__).resolve().parents[2] / 'scenarios/BacktestWeb/Backtest.py').read_text(encoding='utf-8')
    assert 'saved_ids = save_backtest_batch(' in source
    assert 'save_backtest_batch(batch_entries, asignar_tanda_segura=True)' in source
    assert 'result_id = save_backtest_run(' not in source



def test_reserva_id_tanda_serializada_por_usuario(dbstore, monkeypatch):
    module, session = dbstore
    from types import SimpleNamespace

    class FakeColumn:
        def __eq__(self, value):
            return ("usuario", value)

    class FakeQuery:
        def filter(self, condition):
            assert condition == ("usuario", 1)
            return self

        def scalar(self):
            return 41

    class FakeDialect:
        name = "postgresql"

    session.get_bind = lambda: SimpleNamespace(dialect=FakeDialect())
    session.execute = lambda query, args: calls.append(args)
    session.query = lambda expression: FakeQuery()
    module.ResultadoBacktest.id_estrategia = FakeColumn()
    module.ResultadoBacktest.usuario_id = FakeColumn()
    calls = []
    first = entry('AAPL')
    second = entry('MSFT')
    module.save_backtest_batch([first, second], asignar_tanda_segura=True)
    assert first['config_dict']['tanda_id'] == 42
    assert second['config_dict']['tanda_id'] == 42
    assert calls == [{'namespace': 18362026, 'uid': 1}]
    assert session.commits == 1


def test_reserva_rechaza_usuarios_mixtos_sin_publicar(dbstore):
    module, session = dbstore
    a, b = entry('AAPL'), entry('MSFT')
    b['user_id'] = 2
    with pytest.raises(ValueError, match='mezclar usuarios'):
        module.save_backtest_batch([a, b], asignar_tanda_segura=True)
    assert session.commits == 0
    assert session.rollbacks == 1
