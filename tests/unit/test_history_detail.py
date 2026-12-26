import json
import unittest
from types import SimpleNamespace
from scenarios.BacktestWeb.history_detail import (
    configuration_values, detail_summary, event_detail, final_positions, operation_groups,
)
from trading_engine.core.history_metrics import capture_history_metrics, HISTORY_METRICS_KEY

PARAMS = dict(execution_model='close_open', execution_model_version='motor01_native_v1')


def trade(kind, tag='TC-1', *, date='2026-01-01', size=10, entry=100, exit=None,
          pnl=None, ret=None, fee=None, raw=None):
    context = dict(trade_tag=tag, execution=dict(model=PARAMS['execution_model'],
        model_version=PARAMS['execution_model_version'], size=size,
        status='stop_update' if kind == 'ACT_SL' else 'executed', commission_total=fee))
    return SimpleNamespace(id=1, tipo=kind, fecha=date, descripcion='Motivo',
                           precio_entrada=entry, precio_salida=exit, pnl_absoluto=pnl,
                           retorno_pct=ret, signal_context=json.dumps(context) if raw is None else raw)


def result(closed=1):
    return SimpleNamespace(total_trades=closed, return_pct=3, sharpe_ratio=1, max_drawdown=-4,
        profit_factor=2, win_rate=100, sortino_ratio=2, expectancy=1,
        cash_inicial=1000, comision=.001, fecha_inicio_datos='2026-01-01',
        fecha_fin_datos='2026-01-04', intervalo='1d')


def state(positions=None, closed=1):
    return dict(cash_initial=1000, equity_final=1030, closed_trades=closed, last_close=110,
                open_positions=positions or [], pending_signals=[])


def closed_events():
    return [event_detail(trade('COMPRA')), event_detail(trade('ACT_SL', date='2026-01-02')),
            event_detail(trade('VENTA', date='2026-01-04', size=-10, exit=104, pnl=38, ret=3.8, fee=2))]


class HistoryDetailTests(unittest.TestCase):
    def test_group_by_tag_with_stop_and_native_net(self):
        groups, unmatched = operation_groups(closed_events(), PARAMS, state())
        self.assertEqual(unmatched, 0)
        op, = groups
        self.assertEqual(op['sell']['pnl'], 38)
        self.assertEqual(op['sell']['commission'], 2)
        self.assertEqual(op['duration'], 3 * 86400)
        self.assertEqual(len(op['updates']), 1)
        self.assertIsNone(op['last_stop'])
        self.assertIsNone(op['updates'][0]['entry'])

    def test_open_only_if_accredited_position_matches(self):
        event = event_detail(trade('COMPRA'))
        self.assertEqual(operation_groups([event], PARAMS, None), ([], 1))
        position = dict(tag='TC-1', size=10, entry_price=100, stop=95, market_value=1100,
                        unrealized_pnl_gross=100, entry_time='2026-01-01T00:00:00')
        snapshot = state([position], closed=0)
        groups, unmatched = operation_groups([event], PARAMS, snapshot)
        self.assertEqual(unmatched, 0)
        self.assertIsNone(groups[0]['sell'])
        self.assertEqual(groups[0]['last_stop'], 95)
        pos, = final_positions(snapshot)
        self.assertEqual(pos['gross_return'], 10)
        self.assertAlmostEqual(pos['stop_distance'], 100 * 15/110)

    def test_legacy_or_duplicate_not_guessed(self):
        events = closed_events()
        self.assertEqual(operation_groups(events + events[-1:], PARAMS, state()), ([], 4))
        old = event_detail(trade('VENTA', raw='not json'))
        self.assertEqual(operation_groups([old], PARAMS, state()), ([], 1))
        self.assertIsNone(old['tag'])
        events[-1]['size'] = -5
        self.assertEqual(operation_groups(events, PARAMS, state()), ([], 3))

    def test_two_tags_not_mixed_and_invalid_stop_dates(self):
        events = closed_events()
        second = [dict(row, tag='TC-2') for row in events]
        groups, unmatched = operation_groups([events[0], second[0], events[1], second[1],
                                               events[2], second[2]], PARAMS, state(closed=2))
        self.assertEqual([group['tag'] for group in groups], ['TC-1', 'TC-2'])
        self.assertEqual(unmatched, 0)
        events[1]['date'] = '2026-01-05'
        self.assertEqual(operation_groups(events, PARAMS, state()), ([], 3))

    def test_last_stop_uses_final_recorded_level_not_update_count(self):
        events = closed_events()
        events[0]['stop'] = 90
        groups, _ = operation_groups(events, PARAMS, state())
        self.assertEqual(groups[0]['last_stop'], 90)
        events[1]['stop'] = 93.123456
        groups, _ = operation_groups(events, PARAMS, state())
        self.assertEqual(groups[0]['last_stop'], 93.123456)
        events[2]['stop'] = 94.123456
        groups, _ = operation_groups(events, PARAMS, state())
        self.assertEqual(groups[0]['last_stop'], 94.123456)

    def test_open_stop_comes_from_snapshot_even_if_diary_differs(self):
        events = closed_events()[:2]
        events[1]['stop'] = 93
        position = dict(tag='TC-1', size=10, entry_price=100, stop=95.6789)
        groups, _ = operation_groups(events, PARAMS, state([position], closed=0))
        self.assertEqual(groups[0]['last_stop'], 95.6789)
        position['stop'] = None
        groups, _ = operation_groups(events, PARAMS, state([position], closed=0))
        self.assertIsNone(groups[0]['last_stop'])

    def test_summary_native_accounting_and_missing_data(self):
        params = dict(PARAMS, **{HISTORY_METRICS_KEY: capture_history_metrics({'Return [%]': 3.1234})})
        sales = closed_events()[-1:]
        data = detail_summary(result(), params, state(), sales)
        self.assertEqual(data['metrics']['return_pct'], 3.1234)
        self.assertEqual(data['realized'], 38)
        self.assertEqual(data['commissions'], 2)
        self.assertEqual(data['net'], 30)
        self.assertEqual(data['latent'], 0)
        self.assertIsNone(detail_summary(result(), params, state(), [])['realized'])
        self.assertIsNone(detail_summary(result(), {}, None, sales)['equity'])
        self.assertEqual(detail_summary(result(0), PARAMS, state(closed=0), [])['realized'], 0)

    def test_config_excludes_snapshots_preserves_parameters(self):
        values = configuration_values(result(), dict(PARAMS, _execution_state='invalid',
            _history_metrics='invalid', _history_indicators='invalid', _lista_simbolos='ABC', _FULL_EQUITY=True, bad=float('inf')))
        self.assertNotIn('_execution_state', values)
        self.assertNotIn('_history_metrics', values)
        self.assertNotIn('_history_indicators', values)
        self.assertEqual(values['_lista_simbolos'], 'ABC')
        self.assertIs(values['_FULL_EQUITY'], True)
        self.assertIsNone(values['bad'])
