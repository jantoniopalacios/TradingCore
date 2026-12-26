from types import SimpleNamespace
import unittest
from scenarios.BacktestWeb.history_summary import asset_summary, batch_summary
from trading_engine.core.history_metrics import capture_history_metrics, HISTORY_METRICS_KEY


def asset(ret, bh, closed, win, *, native=True, opened=0, ratio=1):
    row = SimpleNamespace(return_pct=ret, sharpe_ratio=ratio, max_drawdown=-20,
                          profit_factor=2, win_rate=win, total_trades=closed)
    params = {HISTORY_METRICS_KEY: capture_history_metrics({
        'Return [%]': ret, 'Buy & Hold Return [%]': bh, 'Win Rate [%]': win,
        'Sharpe Ratio': ratio, 'Max. Drawdown [%]': -20, 'Profit Factor': 2,
    })} if native else {}
    state = {'open_positions': [{} for _ in range(opened)]} if opened is not None else None
    return asset_summary(row, params, state)


class TestHistorySummary(unittest.TestCase):
    def test_native_values_and_weighted_batch(self):
        rows = [asset(20.1234, 10, 4, 75, opened=1), asset(-5, 15, 2, 0)]
        summary = batch_summary(rows)
        self.assertAlmostEqual(summary['return_pct'], 7.5617)
        self.assertEqual(summary['buy_hold_return_pct'], 12.5)
        self.assertAlmostEqual(summary['difference_pp'], -4.9383)
        self.assertEqual(summary['closed'], 6)
        self.assertEqual(summary['win_rate_pct'], 50)
        self.assertEqual(summary['positive'], 1)
        self.assertEqual(summary['open_positions'], 1)

    def test_missing_benchmark_does_not_create_mismatched_comparison(self):
        summary = batch_summary([asset(4, 1, 2, 50), asset(8, 2, 1, 100, native=False, opened=None)])
        self.assertEqual(summary['return_pct'], 6)
        self.assertIsNone(summary['buy_hold_return_pct'])
        self.assertIsNone(summary['difference_pp'])
        self.assertEqual(summary['benchmark_count'], 1)
        self.assertEqual(summary['state_count'], 1)
        self.assertIsNone(summary['open_positions'])
        self.assertIsNone(summary['win_rate_pct'])

    def test_zero_and_undefined_are_distinct(self):
        row = asset(0, 20, 0, None, ratio=float('nan'))
        self.assertEqual(row['return_pct'], 0)
        self.assertIsNone(row['sharpe_ratio'])
        self.assertIsNone(row['profit_factor'])
        self.assertIsNone(row['win_rate_pct'])
        summary = batch_summary([row])
        self.assertEqual(summary['closed'], 0)
        self.assertIsNone(summary['win_rate_pct'])



    def test_indicators_only_from_accredited_aligned_snapshot(self):
        import pandas as pd
        from trading_engine.core.history_indicators import (
            HISTORY_INDICATORS_KEY, capture_history_indicators,
        )

        row = SimpleNamespace(return_pct=0, sharpe_ratio=0, max_drawdown=0,
                              profit_factor=0, win_rate=0, total_trades=0)
        close = pd.Series([100]*6, index=pd.date_range('2026-01-01', periods=6))
        technical = capture_history_indicators(close, 2, 2)
        state = {'as_of': technical['as_of'], 'open_positions': []}
        params = {HISTORY_INDICATORS_KEY: technical, 'momentum_period': 2, 'momentum_ema_period': 2}
        self.assertEqual(asset_summary(row, params, state)['history_indicators'], technical)
        self.assertIsNone(asset_summary(row, {}, state)['history_indicators'])
        self.assertIsNone(asset_summary(row, params, None)['history_indicators'])
        self.assertIsNone(asset_summary(row, params, dict(state, as_of='2026-01-05T00:00:00'))['history_indicators'])
        self.assertIsNone(asset_summary(row, dict(params, momentum_period=3), state)['history_indicators'])
