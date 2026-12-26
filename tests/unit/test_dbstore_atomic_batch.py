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


def execution_state(model='close_open'):
    return {
        'schema_version': 1, 'scope': 'simulated', 'capital_scope': 'per_symbol',
        'execution_model': model, 'execution_model_version': 'motor01_native_v1',
        'as_of': '2026-01-06T00:00:00', 'last_close': 100.0,
        'equity_final': 9466.39, 'cash_initial': 10000.0,
        'commission_rate': .002, 'closed_trades': 1, 'native_stop_enabled': True,
        'open_positions': [], 'pending_signals': [],
    }


def test_motor01_persists_confirmed_economics_and_effective_model(dbstore):
    import json
    import pandas as pd
    module, session = dbstore
    args = entry('AAPL')
    args['config_dict'].update(execution_model='close_close', cash=50, commission=0, native_stop_enabled=False,
                               _execution_state={'untrusted': True})
    args['execution_state'] = execution_state()
    args['trades_df'] = pd.DataFrame([
        dict(Tipo='COMPRA', Fecha='2026-01-03', Trade_Tag='TC-1', Size=99,
             Precio_Entrada=100, Signal_Context='{"trade_tag":"TC-1","fecha_senal":"2026-01-02"}'),
        dict(Tipo='ACT_SL', Fecha='2026-01-03', Trade_Tag='TC-1',
             Signal_Context='{"trigger":"stop_update","stop_loss":95}'),
        dict(Tipo='VENTA', Fecha='2026-01-04', Trade_Tag='TC-1', Size=-99,
             Precio_Entrada=100, Precio_Salida=95, PnL_Absoluto=-533.61,
             Retorno_Pct=-5.39, Comision_Total=38.61,
             Signal_Context='{"trigger":"stop_loss","stop_loss":95}'),
    ], index=[20, 21, 22])
    module.save_backtest_run(**args)
    result, buy, update, sell = session.added
    params = json.loads(result.params_tecnicos)
    assert params['execution_model'] == 'close_open'
    assert params['native_stop_enabled'] is True
    assert params['_execution_state'] == args['execution_state']
    assert (result.cash_inicial, result.comision) == (10000, .002)
    assert buy.fecha == '2026-01-03'
    assert buy.precio_salida is None and buy.pnl_absoluto is None
    assert json.loads(buy.signal_context)['fecha_senal'] == '2026-01-02'
    assert json.loads(buy.signal_context)['execution']['size'] == 99
    assert json.loads(update.signal_context)['execution']['status'] == 'stop_update'
    assert update.pnl_absoluto is None
    assert (sell.precio_salida, sell.pnl_absoluto, sell.retorno_pct) == (95, -533.61, -5.39)
    context = json.loads(sell.signal_context)
    assert context['trigger'] == 'stop_loss'
    assert context['execution']['size'] == -99
    assert context['execution']['commission_total'] == 38.61


def test_motor01_snapshot_without_closed_trades_is_persisted(dbstore):
    import json
    module, session = dbstore
    args = entry('MSFT')
    state = execution_state()
    state['closed_trades'] = 0
    state['pending_signals'] = [{'Tipo': 'COMPRA', 'Estado': 'PENDIENTE'}]
    module.save_backtest_run(**args, execution_state=state)
    result, = session.added
    assert json.loads(result.params_tecnicos)['_execution_state'] == state


def test_motor01_rejects_pending_signal_as_confirmed_operation(dbstore):
    import pandas as pd
    module, session = dbstore
    args = entry('AAPL')
    args['trades_df'] = pd.DataFrame([dict(Tipo='COMPRA', Trade_Tag='TC-1', Estado='PENDIENTE')])
    with pytest.raises(ValueError, match='confirmadas'):
        module.save_backtest_run(**args, execution_state=execution_state())
    assert session.commits == 0
    assert session.rollbacks == 1
    assert session.added == []


def test_motor01_invalid_snapshot_rolls_back_batch(dbstore):
    module, session = dbstore
    first, second = entry('AAPL'), entry('MSFT')
    second['execution_state'] = dict(execution_state(), scope='real')
    with pytest.raises(ValueError, match='Estado final'):
        module.save_backtest_batch([first, second])
    assert session.commits == 0
    assert session.added == []


def test_motor01_legacy_snapshot_does_not_invent_effective_native_stop(dbstore):
    import json
    module, session = dbstore
    args = entry('MSFT')
    state = execution_state()
    del state['native_stop_enabled']
    module.save_backtest_run(**args, execution_state=state)
    result, = session.added
    assert 'native_stop_enabled' not in json.loads(result.params_tecnicos)


def test_motor01_native_stop_metadata_must_be_boolean(dbstore):
    module, session = dbstore
    args = entry('MSFT')
    state = dict(execution_state(), native_stop_enabled='false')
    with pytest.raises(ValueError, match='proteccion nativa'):
        module.save_backtest_run(**args, execution_state=state)
    assert session.commits == 0


@pytest.mark.parametrize('graph_args', [
    {'grafico_html': '<html>legacy</html>'},
    {'graph_snapshot_payload': {'prices': [100, 101]}},
    {'grafico_html': '<html>legacy</html>', 'graph_snapshot_payload': {'prices': [100]}},
])
def test_new_results_never_persist_graphs(dbstore, graph_args):
    module, session = dbstore
    module.save_backtest_run(**entry('AAPL'), **graph_args)
    result, = [x for x in session.added if isinstance(x, FakeResult)]
    assert result.grafico_html is None
    assert session.commits == 1



def test_history_metrics_persist_per_asset_in_existing_transaction(dbstore):
    import json
    from trading_engine.core.history_metrics import capture_history_metrics, stored_history_metrics

    module, session = dbstore
    first, second = entry('AAPL'), entry('MSFT')
    first['config_dict']['_history_metrics'] = 'untrusted'
    first['history_metrics'] = capture_history_metrics({
        'Buy & Hold Return [%]': 4.123456, 'Sortino Ratio': 1.234, 'Expectancy [%]': 0,
    })
    second['history_metrics'] = capture_history_metrics({'Sortino Ratio': float('nan')})
    module.save_backtest_batch([first, second])
    a, b = session.added
    assert session.commits == 1
    assert stored_history_metrics(json.loads(a.params_tecnicos)) == first['history_metrics']
    assert stored_history_metrics(json.loads(b.params_tecnicos)) == second['history_metrics']
    assert a.sortino_ratio == 1.234 and a.expectancy == 0
    assert b.sortino_ratio is None and b.expectancy is None
    assert first['config_dict']['_history_metrics'] == 'untrusted'


def test_history_metrics_cannot_be_injected_or_persisted_with_invalid_schema(dbstore):
    import json
    module, session = dbstore
    args = entry('AAPL')
    args['config_dict']['_history_metrics'] = 'fake'
    module.save_backtest_run(**args)
    result, = session.added
    assert '_history_metrics' not in json.loads(result.params_tecnicos)
    assert result.sortino_ratio is None and result.expectancy is None
    with pytest.raises(ValueError, match='metricas historicas invalida'):
        module.save_backtest_run(**args, history_metrics={'schema_version': 999})
    assert session.rollbacks == 1



def technical_snapshot(prices):
    import pandas as pd
    from trading_engine.core.history_indicators import capture_history_indicators

    close = pd.Series(prices, index=pd.date_range('2026-01-01', periods=len(prices)))
    return capture_history_indicators(close, 2, 2)


def test_history_indicators_persist_per_asset_with_effective_periods(dbstore):
    import json
    from trading_engine.core.history_indicators import stored_history_indicators

    module, session = dbstore
    first, second = entry('AAPL'), entry('MSFT')
    for args, prices in ((first, [100]*6), (second, [100, 103, 105, 99, 110, 125])):
        args['config_dict'].update(momentum_period='14', momentum_ema_period='9',
                                   _history_indicators='untrusted')
        args['execution_state'] = execution_state()
        args['execution_state']['last_close'] = prices[-1]
        args['history_indicators'] = technical_snapshot(prices)
    module.save_backtest_batch([first, second])
    assert session.commits == 1 and session.rollbacks == 0
    for result, args in zip(session.added, (first, second)):
        params = json.loads(result.params_tecnicos)
        assert stored_history_indicators(params) == args['history_indicators']
        assert params['momentum_period'] == params['momentum_ema_period'] == 2
        assert params['_execution_state'] == args['execution_state']
        assert args['config_dict']['momentum_period'] == '14'
        assert args['config_dict']['_history_indicators'] == 'untrusted'
    assert first['history_indicators']['momentum'] == 0
    assert second['history_indicators']['momentum'] != 0


def test_history_indicators_cannot_be_injected_from_config(dbstore):
    import json

    module, session = dbstore
    args = entry('AAPL')
    args['config_dict']['_history_indicators'] = 'fake'
    module.save_backtest_run(**args)
    result, = session.added
    assert '_history_indicators' not in json.loads(result.params_tecnicos)


@pytest.mark.parametrize('bad_date', [False, True])
def test_history_indicators_invalid_snapshot_rolls_back_whole_batch(dbstore, bad_date):
    module, session = dbstore
    first, second = entry('AAPL'), entry('MSFT')
    for args in (first, second):
        args['execution_state'] = execution_state()
        args['history_indicators'] = technical_snapshot([100]*6)
    if bad_date:
        second['history_indicators']['as_of'] = '2026-01-07T00:00:00'
    else:
        second['history_indicators']['schema_version'] = 999
    with pytest.raises(ValueError, match='indicadores'):
        module.save_backtest_batch([first, second])
    assert session.commits == 0
    assert session.rollbacks >= 1
    assert session.added == []
