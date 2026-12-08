"""Pruebas offline del contexto y la confirmacion de ejecuciones."""
from types import SimpleNamespace
import json
import pandas as pd
import pytest
from trading_engine.core.execution_journal import ExecutionJournal


def event(day='02', desc='Compra tecnica'):
    return {'Symbol': 'SYNTH', 'Fecha': f'2026-01-{day} 00:00:00',
            'Descripcion': desc, 'Stop_Loss_Inicial': 95.0,
            'Signal_Context': '{"trigger":"EMA"}'}


def state(n=3):
    s = SimpleNamespace(data=list(range(n)), trades=[], closed_trades=[], orders=[])
    s.buy = lambda **kwargs: s.orders.append(SimpleNamespace(tag=kwargs['tag'], is_contingent=False))
    s.position = SimpleNamespace(close=lambda: s.orders.append(SimpleNamespace(tag=s.trades[0].tag, is_contingent=False)))
    return s


def active(tag):
    return SimpleNamespace(tag=tag, entry_time=pd.Timestamp('2026-01-02'), entry_price=100.0, size=99)


def closed(tag, exit_price=84.0):
    return pd.DataFrame([dict(Tag=tag, EntryTime=pd.Timestamp('2026-01-02'),
                              ExitTime=pd.Timestamp('2026-01-04'), EntryPrice=100.0,
                              ExitPrice=exit_price, Size=99, PnL=-1620.432,
                              ReturnPct=-0.16368, Commission=36.432)])


def test_rejected_order_never_becomes_purchase():
    j, s = ExecutionJournal(), state()
    j.request_entry(s, event())
    assert j.build_history(s, pd.DataFrame()) == []
    s.orders.clear()
    j.observe(s); j.capture_pending(s)
    assert j.build_history(s, pd.DataFrame()) == []
    assert j.pending_signals() == []


def test_pending_order_separate_from_confirmed_history():
    j, s = ExecutionJournal(), state()
    j.observe(s)
    tag = j.request_entry(s, event())
    j.capture_pending(s)
    assert j.build_history(s, pd.DataFrame()) == []
    pending, = j.pending_signals()
    assert pending['Estado'] == 'PENDIENTE'
    assert pending['Tipo'] == 'COMPRA'
    assert pending['Trade_Tag'] == tag


def test_purchase_and_sale_use_native_economics():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    j.observe(s)
    j.request_exit(s, event('04', 'StopLoss (TrailingBase)'))
    s.orders.clear(); s.closed_trades = s.trades; s.trades = []
    j.observe(s); j.capture_pending(s)
    buy, sell = j.build_history(s, closed(tag))
    assert buy['Precio_Entrada'] == 100
    assert buy['Size'] == 99 and sell['Size'] == -99
    assert sell['Precio_Salida'] == 84
    assert sell['PnL_Absoluto'] == pytest.approx(-1620.432)
    assert sell['Retorno_Pct'] == pytest.approx(-16.368)
    assert sell['Comision_Total'] == pytest.approx(36.432)
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    context = json.loads(sell['Signal_Context'])
    assert context['trigger'] == 'EMA' and context['trade_tag'] == tag
    assert context['fecha_senal'] == '2026-01-04 00:00:00'


def test_open_position_not_omitted_from_history():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    j.observe(s); j.capture_pending(s)
    buy, = j.build_history(s, pd.DataFrame())
    assert buy['Tipo'] == 'COMPRA' and buy['Precio_Entrada'] == 100


def test_artificial_close_not_operational_sale():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    j.observe(s); j.capture_pending(s)
    s.closed_trades = s.trades; s.trades = []
    buy, = j.build_history(s, closed(tag))
    assert buy['Tipo'] == 'COMPRA'
    assert j.pending_signals() == []


def test_last_bar_exit_remains_pending_despite_artificial_close():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    j.observe(s); j.request_exit(s, event('04', 'Venta tecnica')); j.capture_pending(s)
    s.orders.clear(); s.closed_trades = s.trades; s.trades = []
    assert [r['Tipo'] for r in j.build_history(s, closed(tag))] == ['COMPRA']
    pending, = j.pending_signals()
    assert pending['Tipo'] == 'VENTA' and pending['Estado'] == 'PENDIENTE'


def test_last_bar_entry_not_confirmed_by_finalizer():
    j, s = ExecutionJournal(), state()
    j.observe(s); tag = j.request_entry(s, event()); j.capture_pending(s)
    s.orders.clear(); s.trades = [active(tag)]
    assert j.build_history(s, pd.DataFrame()) == []
    assert j.pending_signals()[0]['Tipo'] == 'COMPRA'


def test_stop_update_belongs_to_confirmed_position():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    j.observe(s)
    update = dict(event('03'), Nuevo_SL=98.0)
    j.record_stop_update(s, update)
    buy, sl = j.build_history(s, pd.DataFrame())
    assert buy['Tipo'] == 'COMPRA' and sl['Tipo'] == 'ACT_SL'
    assert sl['Nuevo_SL'] == 98.0 and sl['Trade_Tag'] == tag
    assert sl['PnL_Absoluto'] == 'N/A'


def test_same_bar_entry_and_exit_keep_order():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.closed_trades = [active(tag)]
    j.observe(s); j.capture_pending(s)
    data = closed(tag)
    data.loc[0, 'ExitTime'] = data.loc[0, 'EntryTime']
    buy, sell = j.build_history(s, data)
    assert buy['Fecha'] == sell['Fecha']
    assert (buy['Tipo'], sell['Tipo']) == ('COMPRA', 'VENTA')
    assert sell['Descripcion'] == 'Cierre del motor (motivo no identificado)'


def test_unobserved_early_broker_exit_not_mistaken_for_finalizer():
    j, s = ExecutionJournal(), state(2)
    tag = j.request_entry(s, event()); j.observe(s)
    s.data.append(3); s.orders.clear(); s.closed_trades = [active(tag)]
    assert [r['Tipo'] for r in j.build_history(s, closed(tag))] == ['COMPRA', 'VENTA']


def test_duplicate_native_tag_fails_loudly():
    j, s = ExecutionJournal(), state()
    tag = j.request_entry(s, event())
    with pytest.raises(RuntimeError, match='sin tag unico'):
        j.build_history(s, pd.concat([closed(tag), closed(tag)], ignore_index=True))


class CandleData:
    def __init__(self, opens, lows, closes=None):
        self.Open = opens
        self.Low = lows
        self.Close = closes if closes is not None else opens

    def __len__(self):
        return len(self.Open)


def native_state():
    s = state()
    s.data = CandleData([100,100], [99,99])
    s.native_stop_enabled = True
    s.my_stop_loss = 95.0
    s.buy = lambda **kwargs: s.orders.append(SimpleNamespace(**kwargs, is_contingent=False))
    return s


@pytest.mark.parametrize('opening,low,price', [(100,90,95), (100,95,95), (88,85,88)])
def test_native_stop_context_survives_without_sl_column(opening, low, price):
    j, s = ExecutionJournal(), native_state()
    tag = j.request_entry(s, event())
    assert s.orders[0].sl == 95
    s.orders.clear()
    s.data = CandleData([100,100,100,opening], [99,99,99,low], [100]*4)
    s.closed_trades = [active(tag)]
    j.observe(s)
    result = closed(tag, exit_price=price).assign(ExitBar=3, SL=None)
    buy, sell = j.build_history(s, result, exclude_finalization=False)
    assert sell['Descripcion'] == 'StopLoss (TrailingBase)'
    assert sell['Stop_Loss_Inicial'] == 95
    context = json.loads(sell['Signal_Context'])
    assert context['execution_cause'] == 'native_stop'
    assert context['stop_loss'] == 95
    assert context['execution_low'] == low
    assert context['fecha_stop_vigente'] == '2026-01-02 00:00:00'
    assert sell['Precio_Salida'] == price


def test_latest_native_protection_retains_source_after_gap():
    j, s = ExecutionJournal(), native_state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    s.data = CandleData([100]*3, [99]*3)
    j.observe(s)
    update = dict(event('03'), Nuevo_SL=98)
    j.record_stop_update(s, update, native_stop=98, source='BreakEven')
    assert s.trades[0].sl == 98
    s.data = CandleData([100,100,100,97], [99,99,99,96])
    s.closed_trades = s.trades; s.trades = []
    j.observe(s)
    buy, change, sell = j.build_history(s, closed(tag, exit_price=97).assign(ExitBar=3), exclude_finalization=False)
    assert change['Tipo'] == 'ACT_SL'
    assert sell['Descripcion'] == 'StopLoss (BreakEven)'
    assert sell['Stop_Loss_Inicial'] == 98
    assert json.loads(sell['Signal_Context'])['fecha_stop_vigente'] == '2026-01-03 00:00:00'


def test_native_stop_attribution_rejects_retroactive_level():
    j, s = ExecutionJournal(), native_state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    s.data = CandleData([100]*3, [99,99,97])
    j.observe(s)
    j.record_stop_update(s, dict(event('03'), Nuevo_SL=98), native_stop=98, source='BreakEven')
    s.closed_trades = s.trades; s.trades = []
    result = closed(tag, exit_price=98).assign(ExitBar=2, ExitTime=pd.Timestamp('2026-01-03'))
    _, _, sell = j.build_history(s, result, exclude_finalization=False)
    assert sell['Descripcion'] == 'Cierre del motor (motivo no identificado)'


def test_technical_exit_has_precedence_over_stop_in_same_candle():
    j, s = ExecutionJournal(), native_state()
    tag = j.request_entry(s, event())
    s.orders.clear(); s.trades = [active(tag)]
    s.data = CandleData([100]*3, [99]*3)
    j.observe(s)
    j.request_exit(s, event('03', 'Venta tecnica'))
    s.data = CandleData([100,100,100,88], [99,99,99,85])
    s.orders.clear(); s.closed_trades = s.trades; s.trades = []
    j.observe(s)
    buy, sell = j.build_history(s, closed(tag, exit_price=88).assign(ExitBar=3), exclude_finalization=False)
    assert sell['Descripcion'] == 'Venta tecnica'


def test_native_stop_attribution_does_not_invent_cause_for_other_fill():
    j, s = ExecutionJournal(), native_state()
    tag = j.request_entry(s, event())
    s.data = CandleData([100]*4, [99,99,99,90])
    s.orders.clear(); s.closed_trades = [active(tag)]
    j.observe(s)
    _, sell = j.build_history(s, closed(tag, exit_price=90).assign(ExitBar=3), exclude_finalization=False)
    assert sell['Descripcion'] == 'Cierre del motor (motivo no identificado)'


@pytest.mark.parametrize('stop', [0, 100, -1, 101, float('nan')])
def test_invalid_native_initial_stop_never_submits_order(stop):
    j, s = ExecutionJournal(), native_state()
    s.my_stop_loss = stop
    with pytest.raises(ValueError, match='stop inicial nativo'):
        j.request_entry(s, event())
    assert not s.orders and not j.entry_signals and not j.protection
