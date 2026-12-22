import json
from datetime import timedelta
import unittest

from trading_engine.core.history_metrics import (
    HISTORY_METRICS_KEY, capture_history_metrics, stored_history_metrics,
)


class TestHistoryMetrics(unittest.TestCase):
    def test_native_values_are_not_rounded_or_converted_to_fractions(self):
        snapshot = capture_history_metrics({
            "Return [%]": 1.23456789, "Buy & Hold Return [%]": -3.2,
            "Sortino Ratio": 1.25, "Expectancy [%]": 0.75,
            "Win Rate [%]": 0, "Avg. Trade Duration": timedelta(days=2, hours=3),
        })
        metrics = snapshot["metrics"]
        self.assertEqual(metrics["return_pct"], 1.23456789)
        self.assertEqual(metrics["buy_hold_return_pct"], -3.2)
        self.assertEqual(metrics["sortino_ratio"], 1.25)
        self.assertEqual(metrics["expectancy_pct"], 0.75)
        self.assertEqual(metrics["win_rate_pct"], 0)
        self.assertEqual(metrics["avg_trade_duration_seconds"], 183600)
        self.assertEqual(stored_history_metrics({HISTORY_METRICS_KEY: json.loads(json.dumps(snapshot, allow_nan=False))}), snapshot)

    def test_unavailable_values_remain_null_and_duration_requires_units(self):
        snapshot = capture_history_metrics({
            "Sharpe Ratio": float("nan"), "Profit Factor": float("inf"),
            "Sortino Ratio": float("-inf"), "Avg. Trade Duration": 12,
            "Win Rate [%]": 0,
        })
        self.assertEqual(snapshot["metrics"]["win_rate_pct"], 0)
        for key in ("sharpe_ratio", "profit_factor", "sortino_ratio", "expectancy_pct", "avg_trade_duration_seconds"):
            self.assertIsNone(snapshot["metrics"][key])
        json.dumps(snapshot, allow_nan=False)

    def test_legacy_and_invalid_snapshots_are_not_interpreted(self):
        self.assertIsNone(stored_history_metrics({}))
        snapshot = capture_history_metrics({})
        snapshot["schema_version"] = 2
        self.assertIsNone(stored_history_metrics({HISTORY_METRICS_KEY: snapshot}))
        snapshot["schema_version"] = 1
        snapshot["metrics"]["return_pct"] = float("nan")
        self.assertIsNone(stored_history_metrics({HISTORY_METRICS_KEY: snapshot}))
        snapshot["metrics"]["return_pct"] = "5"
        self.assertIsNone(stored_history_metrics({HISTORY_METRICS_KEY: snapshot}))
