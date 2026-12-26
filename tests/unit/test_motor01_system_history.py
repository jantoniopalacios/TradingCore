"""Regresion de MOTOR-01 con System y el broker real, sin datos externos."""
import logging
import json
import pandas as pd
import pytest
from scenarios.BacktestWeb.estrategia_system import System
from trading_engine.core import Logica_Trading
from trading_engine.core.Backtest_Runner import (
    run_backtest_for_symbol, run_multi_symbol_backtest, EXECUTION_MODEL_VERSION,
)


def audit_strategy(**params):
    class AuditSystem(System):
        posicion_inicial_diagnostico = True
        ema_config_version = 3
        ema_buy = {}
        ema_sell = {}
        ema_fast_period = None
        ema_slow_period = None
        # No heredar filtros activados por otros tests de configuracion.
        rsi = False
        macd = False
        stoch_fast = stoch_mid = stoch_slow = False
        bb_active = volume_active = atr_enabled = margen_seguridad_active = False
        breakeven_enabled = stoploss_swing_enabled = False

    for key, value in params.items():
        setattr(AuditSystem, key, value)
    return AuditSystem


def candles(opens, closes, lows, highs=None):
    if highs is None:
        highs = [max(o,c)+1 for o,c in zip(opens,closes)]
    data = pd.DataFrame({'Open': opens, 'Close': closes, 'Low': lows,
                         'High': highs, 'Volume': 1000},
                        index=pd.date_range('2026-01-01', periods=len(opens)))
    assert (data.Low <= data[['Open','Close']].min(axis=1)).all()
    assert (data.High >= data[['Open','Close']].max(axis=1)).all()
    return data


def run(opens, closes, lows, cash=10000, commission=0.002, *,
        execution_model='close_open', stop_pct=0.05, strategy_params=None, highs=None):
    data = candles(opens, closes, lows, highs)
    return run_backtest_for_symbol(data, audit_strategy(**(strategy_params or {})),
                                  'SYNTH', cash, commission, stop_pct,
                                  logging.getLogger(__name__), execution_model=execution_model)


def sales(history):
    return [row for row in history if row['Tipo'] == 'VENTA']


@pytest.mark.parametrize('commission', [0, 0.002])
@pytest.mark.parametrize('execution_model', ['close_open', 'close_close'])
def test_confirmed_sale_matches_native_economics(commission, execution_model):
    stats, history, _ = run([100,100,100,88,82,85], [100,100,98,84,85,86], [99,99,97,80,81,84],
                            commission=commission, execution_model=execution_model)
    buy, sell = history
    native = stats['_trades'].iloc[0]
    assert (buy['Tipo'], sell['Tipo']) == ('COMPRA','VENTA')
    assert buy['Trade_Tag'] == sell['Trade_Tag'] == native.Tag
    assert buy['Precio_Entrada'] == native.EntryPrice
    assert sell['Precio_Salida'] == native.ExitPrice == 88
    assert pd.isna(native.SL)  # 0.6.5 pierde SL si el precio del gap es distinto.
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    assert sell['PnL_Absoluto'] == pytest.approx(native.PnL)
    assert sell['Retorno_Pct'] == pytest.approx(native.ReturnPct*100)
    assert sell['Comision_Total'] == pytest.approx(native.Commission)
    context = json.loads(sell['Signal_Context'])
    assert context['trade_tag'] == native.Tag
    assert context['trigger'] == 'stop_loss'
    assert context['stop_loss'] == 95.0
    assert context['fecha_stop_vigente'] == '2026-01-02 00:00:00'
    assert context['fecha_activacion'] == '2026-01-04 00:00:00'
    assert stats['execution_model'] == execution_model
    assert stats['execution_model_version'] == EXECUTION_MODEL_VERSION


def test_rejected_buy_does_not_create_history_or_stop():
    stats, history, _ = run([100]*6, [100]*6, [99]*6, cash=50)
    assert stats['# Trades'] == 0
    assert history == []
    assert stats['_strategy'].my_stop_loss is None
    assert stats['_strategy'].pending_signals == []
    assert not stats['_strategy'].orders


@pytest.mark.parametrize('low', [90, 95])
@pytest.mark.parametrize('execution_model', ['close_open', 'close_close'])
def test_native_stop_triggers_on_intrabar_low_even_if_close_recovers(low, execution_model):
    stats, history, _ = run([100]*6, [100]*6, [99,99,99,low,99,99], execution_model=execution_model)
    sell, = sales(history)
    assert sell['Fecha'] == '2026-01-04 00:00:00'
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    assert sell['Precio_Salida'] == 95
    assert sell['PnL_Absoluto'] == pytest.approx(-533.61)
    assert stats['# Trades'] == 1
    assert stats['Open Trades'] == 0
    assert stats['_strategy'].my_stop_loss is None


@pytest.mark.parametrize('execution_model,entry_day', [('close_open','03'), ('close_close','02')])
def test_initial_stop_can_close_before_first_position_observation(execution_model, entry_day):
    stats, history, _ = run([100]*4, [100]*4, [99,90,90,99], execution_model=execution_model)
    buy, sell = history
    assert buy['Fecha'] == f'2026-01-{entry_day} 00:00:00'
    # El minimo de la vela de senal (dia 2) es anterior al stop, incluso en Close/Close.
    assert sell['Fecha'] == '2026-01-03 00:00:00'
    assert buy['Trade_Tag'] == sell['Trade_Tag']
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    assert stats['# Trades'] == 1


@pytest.mark.parametrize('model', ['close_open', 'close_close'])
def test_low_of_signal_candle_does_not_trigger_future_stop(model):
    stats, history, _ = run([100]*4, [100]*4, [99,90,99,99], execution_model=model)
    assert [row['Tipo'] for row in history] == ['COMPRA']
    assert stats['Open Trades'] == 1
    assert stats['# Trades'] == 0


def test_gap_below_stop_on_opening_entry():
    stats, history, _ = run([100,100,88,100], [100,100,100,100], [99,99,85,99])
    buy, sell = history
    assert buy['Fecha'] == sell['Fecha'] == '2026-01-03 00:00:00'
    assert buy['Precio_Entrada'] == sell['Precio_Salida'] == 88
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    assert stats['# Trades'] == 1


def test_new_stop_not_retroactive_and_works_next_bar():
    stats, history, _ = run([100,100,100,110], [100,100,110,110], [99,99,99,104.5])
    buy, update, sell = history
    assert update['Tipo'] == 'ACT_SL'
    assert update['Fecha'] == '2026-01-03 00:00:00'
    assert update['Stop_Loss_Inicial'] == 95
    assert update['Nuevo_SL'] == pytest.approx(104.5)
    assert sell['Fecha'] == '2026-01-04 00:00:00'
    assert sell['Precio_Salida'] == pytest.approx(104.5)
    context = json.loads(sell['Signal_Context'])
    assert context['stop_loss'] == pytest.approx(104.5)
    assert context['fecha_stop_vigente'] == update['Fecha']
    assert stats['# Trades'] == 1


@pytest.mark.parametrize('params,source', [
    ({'breakeven_enabled': True, 'breakeven_trigger_pct': .02}, 'BreakEven'),
    ({'stoploss_swing_enabled': True, 'stoploss_swing_lookback': 2,
      'stoploss_swing_buffer': 1.0}, 'Swing'),
    ({'rsi': True, 'rsi_period': None, 'rsi_ind': pd.Series([50.0, 50.0]),
      'rsi_trailing_limit': 50, 'trailing_pct_below': .02,
      'trailing_pct_above': .10, 'rsi_strength_threshold': 0,
      'rsi_minimo': False, 'rsi_ascendente': False,
      'rsi_maximo': False, 'rsi_descendente': False}, 'TrailingRSI<=Limite'),
])
def test_protection_variants_update_native_stop(params, source):
    stats, history, _ = run([100]*4, [100]*4, [99,99,99,98], strategy_params=params)
    buy, update, sell = history
    assert update['Tipo'] == 'ACT_SL' and update['Nuevo_SL'] == 98
    assert sell['Descripcion'] == f'StopLoss ({source})'
    assert sell['Fecha'] == '2026-01-04 00:00:00'
    assert stats['# Trades'] == 1


def test_calculated_stop_above_close_is_pending_market_exit(monkeypatch):
    monkeypatch.setattr(Logica_Trading, '_trailing_ref', 'high')
    stats, history, _ = run([100]*3, [100]*3, [99]*3, highs=[101,101,120])
    # No se ha disparado el stop de 95: el nuevo nivel 114 surge al cierre.
    assert [row['Tipo'] for row in history] == ['COMPRA']
    strategy = stats['_strategy']
    assert strategy.trades[0].sl == 95
    assert strategy.my_stop_loss == 95
    pending, = strategy.pending_signals
    assert pending['Tipo'] == 'VENTA'
    assert pending['Descripcion'] == 'Proteccion calculada al cierre (TrailingBase)'
    assert json.loads(pending['Signal_Context'])['stop_propuesto'] == pytest.approx(114)


def test_open_position_marked_to_market_without_liquidation():
    stats, history, _ = run([100,100,101,102,103,104], [100,100,101,102,103,104], [99,99,100,101,102,103])
    assert stats['# Trades'] == 0
    assert stats['Open Trades'] == 1
    assert [row['Tipo'] for row in history] == ['COMPRA'] + ['ACT_SL']*4
    strategy = stats['_strategy']
    trade, = strategy.trades
    assert trade.sl == pytest.approx(98.8)
    assert strategy.my_stop_loss == pytest.approx(98.8)
    assert strategy.pending_signals == []
    expected_equity = 10000 + trade.size * (104 - trade.entry_price) - abs(trade.size * trade.entry_price) * .002
    assert stats['Equity Final [$]'] == pytest.approx(expected_equity)


def test_stop_triggered_on_last_bar_is_confirmed():
    stats, history, _ = run([100,100,100,88], [100,100,100,84], [99,99,99,80])
    sell, = sales(history)
    assert sell['Fecha'] == '2026-01-04 00:00:00'
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    assert stats['_strategy'].pending_signals == []


def test_technical_sale_on_last_bar_remains_pending(monkeypatch):
    monkeypatch.setattr(Logica_Trading, 'check_ema_sell_signal',
                        lambda s: (len(s.data) == 4, 'Venta tecnica de prueba'))
    stats, history, _ = run([100]*4, [100]*4, [99]*4)
    assert [row['Tipo'] for row in history] == ['COMPRA']
    assert stats['Open Trades'] == 1
    pending, = stats['_strategy'].pending_signals
    assert pending['Tipo'] == 'VENTA'
    assert pending['Fecha'] == '2026-01-04 00:00:00'
    assert stats['_strategy'].trades[0].sl == 95


@pytest.mark.parametrize('model,day,price', [('close_open','05',110), ('close_close','04',100)])
def test_technical_sale_executes_in_selected_model(monkeypatch, model, day, price):
    monkeypatch.setattr(Logica_Trading, 'check_ema_sell_signal',
                        lambda s: (len(s.data) == 4, 'Venta tecnica de prueba'))
    stats, history, _ = run([100,100,100,100,110], [100,100,100,100,110], [99,99,99,99,109],
                            execution_model=model)
    sell, = sales(history)
    assert sell['Descripcion'] == 'Venta tecnica de prueba'
    assert sell['Fecha'] == f'2026-01-{day} 00:00:00'
    assert sell['Fecha_Senal'] == '2026-01-04 00:00:00'
    assert sell['Precio_Salida'] == price
    assert stats['Open Trades'] == 0


@pytest.mark.parametrize('model,day,price', [('close_open','03',110), ('close_close','02',100)])
def test_entry_model_uses_selected_price(model, day, price):
    stats, history, _ = run([100,100,110,110], [100,100,110,110], [99,99,109,109], execution_model=model)
    buy = history[0]
    assert buy['Fecha'] == f'2026-01-{day} 00:00:00'
    assert buy['Precio_Entrada'] == price
    assert buy['Fecha_Senal'] == '2026-01-02 00:00:00'
    assert stats['Open Trades'] == 1


def test_buy_on_last_bar_remains_pending():
    stats, history, _ = run([100,100], [100,100], [99,99])
    assert history == []
    pending, = stats['_strategy'].pending_signals
    assert pending['Tipo'] == 'COMPRA'
    assert stats['Open Trades'] == stats['# Trades'] == 0


@pytest.mark.parametrize('stop_pct', [0, 1, -.01, float('nan')])
def test_invalid_initial_protection_is_explicitly_rejected(stop_pct):
    with pytest.raises(ValueError, match='stop base nativo'):
        run([100]*4, [100]*4, [99]*4, stop_pct=stop_pct)


def test_invalid_model_is_not_silently_substituted():
    with pytest.raises(ValueError, match='Modelo de ejecucion no valido'):
        run([100]*4, [100]*4, [99]*4, execution_model='invalid')


def test_multi_symbol_runner_exposes_effective_model_and_open_positions():
    data = candles([100]*4, [100]*4, [99]*4)
    results, history, _ = run_multi_symbol_backtest(
        {'SYNTH': data}, audit_strategy(),
        {'cash': 10000, 'stoploss_percentage_below_close': .05,
         'execution_model': 'close_close'},
        ['SYNTH'], 2, logging.getLogger(__name__),
    )
    assert results.attrs['execution_model'] == 'close_close'
    assert results.attrs['execution_model_version'] == EXECUTION_MODEL_VERSION
    position, = results.attrs['open_positions']['SYNTH']
    assert position['stop'] == 95
    assert position['entry_time'].startswith('2026-01-02')
    assert results.attrs['pending_signals']['SYNTH'] == []
    assert results.iloc[0]['Total Trades'] == 0
    assert history['Tipo'].tolist() == ['COMPRA']


def test_multi_symbol_execution_snapshot_is_per_symbol_and_marked_to_market():
    data = candles([100]*4, [100]*4, [99]*4)
    results, history, _ = run_multi_symbol_backtest(
        {'SYNTH': data}, audit_strategy(),
        {'cash': 10000, 'commission': .002, 'stoploss_percentage_below_close': .05},
        ['SYNTH'], 2, logging.getLogger(__name__),
    )
    state = results.attrs['execution_states']['SYNTH']
    assert state['scope'] == 'simulated' and state['capital_scope'] == 'per_symbol'
    assert state['as_of'] == '2026-01-04T00:00:00'
    assert state['execution_model'] == 'close_open'
    assert state['native_stop_enabled'] is True
    assert state['closed_trades'] == 0
    assert state['equity_final'] == pytest.approx(9980.2)
    position, = state['open_positions']
    assert position['market_value'] == 9900
    assert position['unrealized_pnl_gross'] == 0
    json.dumps(state, allow_nan=False)


def test_momentum_real_broker_signal_and_execution():
    prices = [100, 101, 103, 105, 104, 102, 100, 99]
    stats, history, _ = run(
        prices, prices, [p-1 for p in prices], stop_pct=0.5,
        strategy_params=dict(posicion_inicial_diagnostico=False,
                             momentum_active=True, momentum_period=1,
                             momentum_ema_period=2,
                             momentum_buy_positive='signal',
                             momentum_sell_negative='signal'))
    buy, sell = [row for row in history if row['Tipo'] in ('COMPRA', 'VENTA')]
    assert buy['Tipo'] == 'COMPRA' and sell['Tipo'] == 'VENTA'
    assert buy['Precio_Entrada'] == 103
    assert sell['Precio_Salida'] == 102
    assert sell['Descripcion'] == 'Momentum: negative'
    ctx = json.loads(buy['Signal_Context'])['indicadores']['Momentum']
    assert ctx['valor'] == pytest.approx(1.0)
    assert ctx['fecha_referencia'] == '2026-01-02 00:00:00'


def test_momentum_analysis_only_preserves_native_economics():
    prices = [100, 101, 103, 105, 104, 102, 100, 99]
    args = (prices, prices, [p-1 for p in prices])
    base, _, _ = run(*args, stop_pct=0.5, strategy_params=dict(momentum_active=False))
    analysis, _, _ = run(*args, stop_pct=0.5,
                         strategy_params=dict(momentum_active=True, momentum_period=200,
                                              momentum_ema_period=100))
    pd.testing.assert_frame_equal(base['_trades'], analysis['_trades'])
    assert base['Equity Final [$]'] == analysis['Equity Final [$]']
    assert base['Start'] == analysis['Start']



def test_history_metrics_match_native_stats_per_symbol():
    from trading_engine.core.history_metrics import capture_history_metrics

    stocks = {
        'FLAT': candles([100]*6, [100]*6, [99]*6),
        'FALL': candles([100,100,100,88,82,85], [100,100,98,84,85,86], [99,99,97,80,81,84]),
    }
    results, _, objects = run_multi_symbol_backtest(
        stocks, audit_strategy(),
        {'cash': 10000, 'commission': .002, 'stoploss_percentage_below_close': .05},
        list(stocks), 2, logging.getLogger(__name__),
    )
    snapshots = results.attrs['history_metrics']
    assert set(snapshots) == set(stocks)
    for symbol, bt in objects.items():
        native = bt._results
        snapshot = snapshots[symbol]
        assert snapshot == capture_history_metrics(native)
        assert snapshot['metrics']['buy_hold_return_pct'] == pytest.approx(native['Buy & Hold Return [%]'])
        json.dumps(snapshot, allow_nan=False)
    assert snapshots['FLAT']['metrics']['expectancy_pct'] is None
    assert snapshots['FALL']['metrics']['expectancy_pct'] is not None



@pytest.mark.parametrize('active', [False, True])
def test_history_indicators_match_original_candles_for_each_symbol(active):
    from trading_engine.core.history_indicators import (
        HISTORY_INDICATORS_KEY, stored_history_indicators,
    )
    from trading_engine.indicators.Filtro_Momentum import (
        momentum_roc, momentum_ema, BUY_CONDITIONS, SELL_CONDITIONS, GLOBAL_CONDITIONS,
    )

    params = {f'momentum_{side}_{key}': 'off'
              for side, conditions in [('buy', BUY_CONDITIONS), ('sell', SELL_CONDITIONS)]
              for key in conditions}
    params.update({f'momentum_global_{key}': False for key in GLOBAL_CONDITIONS})
    params.update(momentum_active=active, momentum_period=2, momentum_ema_period=3)
    flat = candles([100]*8, [100]*8, [99]*8)
    varied_prices = [100, 103, 105, 101, 110, 108, 99, 112]
    varied = candles(varied_prices, varied_prices, [p-1 for p in varied_prices])
    # La ultima fila descargada se descartara al limpiar OHLCV.
    varied.loc[varied.index[-1], 'Volume'] = float('nan')
    stocks = {'FLAT': flat, 'VARIED': varied, 'SHORT': flat.iloc[:1]}
    results, _, objects = run_multi_symbol_backtest(
        stocks, audit_strategy(**params),
        {'cash': 10000, 'commission': .002, 'stoploss_percentage_below_close': .05},
        list(stocks), 2, logging.getLogger(__name__),
    )
    snapshots = results.attrs['history_indicators']
    assert set(snapshots) == set(objects) == {'FLAT', 'VARIED'}
    for symbol, bt in objects.items():
        strategy = bt._results['_strategy']
        cleaned = stocks[symbol].dropna()['Close']
        mom = momentum_roc(cleaned, 2)
        ema = momentum_ema(mom, 3)
        snapshot = snapshots[symbol]
        state = results.attrs['execution_states'][symbol]
        assert snapshot['as_of'] == state['as_of'] == cleaned.index[-1].isoformat()
        assert state['last_close'] == cleaned.iloc[-1]
        assert snapshot['momentum_period'] == 2
        assert snapshot['momentum_ema_period'] == 3
        assert snapshot['momentum'] == pytest.approx(mom[-1])
        assert snapshot['momentum_ema'] == pytest.approx(ema[-1])
        assert snapshot['momentum_change_pp'] == pytest.approx(mom[-1] - mom[-2])
        assert snapshot['momentum_ema_change_pp'] == pytest.approx(ema[-1] - ema[-2])
        assert snapshot['momentum_difference_pp'] == pytest.approx(mom[-1] - ema[-1])
        if active:
            assert snapshot['momentum'] == pytest.approx(strategy._momentum_values[-1])
            assert snapshot['momentum_ema'] == pytest.approx(strategy._momentum_ema_values[-1])
        else:
            assert strategy._momentum_values is None
            assert strategy._momentum_ema_values is None
        assert stored_history_indicators({HISTORY_INDICATORS_KEY: snapshot}) == snapshot
        json.dumps(snapshot, allow_nan=False)
    assert snapshots['FLAT']['momentum'] == 0
    assert snapshots['FLAT']['momentum_ema'] == 0
    assert snapshots['VARIED']['momentum'] != 0


def test_history_indicators_failure_does_not_discard_backtest(monkeypatch, caplog):
    from trading_engine.core import Backtest_Runner

    def unavailable(*args, **kwargs):
        raise ValueError('serie no acreditable')

    monkeypatch.setattr(Backtest_Runner, 'capture_history_indicators', unavailable)
    data = candles([100]*4, [100]*4, [99]*4)
    results, history, objects = run_multi_symbol_backtest(
        {'SYNTH': data}, audit_strategy(momentum_active=False),
        {'cash': 10000, 'commission': .002, 'stoploss_percentage_below_close': .05},
        ['SYNTH'], 2, logging.getLogger(__name__),
    )
    assert list(results['Symbol']) == ['SYNTH']
    assert set(objects) == {'SYNTH'}
    assert results.attrs['history_indicators'] == {}
    assert 'SYNTH' in results.attrs['execution_states']
    assert 'SYNTH' in results.attrs['history_metrics']
    assert history['Tipo'].tolist() == ['COMPRA']
    assert 'serie no acreditable' in caplog.text
