import json
import unittest
from types import SimpleNamespace

import pandas as pd

from scenarios.BacktestWeb.history_columns import (
    DEFAULT_HISTORY_VIEW, HISTORY_COLUMNS, HISTORY_COLUMN_BY_KEY, HISTORY_VIEWS,
    project_history_row,
)
from scenarios.BacktestWeb.history_summary import asset_summary, batch_summary
from trading_engine.core.history_indicators import HISTORY_INDICATORS_KEY, capture_history_indicators
from trading_engine.core.history_metrics import HISTORY_METRICS_KEY, capture_history_metrics


def result():
    return SimpleNamespace(total_trades=0, return_pct=4.5, max_drawdown=-4.5,
                           sharpe_ratio=0, profit_factor=0, win_rate=0)


def state(positions=()):
    return dict(as_of="2026-01-06T00:00:00", last_close=110.0,
                open_positions=list(positions), pending_signals=[{"Tipo": "VENTA"}])


class TestHistoryColumns(unittest.TestCase):
    def test_views_are_ordered_subsets_of_one_catalog(self):
        keys = [column["key"] for column in HISTORY_COLUMNS]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(keys), set(HISTORY_COLUMN_BY_KEY))
        self.assertIn(DEFAULT_HISTORY_VIEW, HISTORY_VIEWS)
        self.assertEqual(set(HISTORY_VIEWS), {"tracking", "evaluation"})
        for view in HISTORY_VIEWS.values():
            selected = view["columns"]
            self.assertEqual(selected[0], "symbol")
            self.assertEqual(selected[-1], "graph")
            self.assertEqual(len(selected), len(set(selected)))
            self.assertTrue(set(selected) <= set(keys))
        self.assertFalse(HISTORY_COLUMN_BY_KEY["graph"]["sortable"])
        self.assertIn("direction", HISTORY_COLUMN_BY_KEY["momentum"]["filters"])
        self.assertEqual(HISTORY_COLUMN_BY_KEY["closed"]["label"], "CERRADAS")

    def test_catalogue_preserves_summary_semantics(self):
        summary = batch_summary([asset_summary(result(), {}, state())])
        for column in HISTORY_COLUMNS:
            if column["summary_key"]:
                self.assertIn(column["summary_key"], summary)
        self.assertNotIn("profit_factor", summary)
        self.assertIsNone(HISTORY_COLUMN_BY_KEY["profit_factor"]["summary_key"])
        self.assertIsNone(HISTORY_COLUMN_BY_KEY["momentum"]["summary_key"])
        json.dumps(HISTORY_COLUMNS, allow_nan=False)
        json.dumps(HISTORY_VIEWS, allow_nan=False)

    def test_row_uses_accredited_values_with_original_precision(self):
        close = pd.Series([100, 103, 105, 101, 109, 110],
                          index=pd.date_range("2026-01-01", periods=6))
        technical = capture_history_indicators(close, 2, 2)
        params = {
            HISTORY_INDICATORS_KEY: technical, "momentum_period": 2, "momentum_ema_period": 2,
            HISTORY_METRICS_KEY: capture_history_metrics({"Return [%]": 4.123456, "Buy & Hold Return [%]": 10}),
        }
        execution = state([{"tag": "T1", "size": 20, "stop": 95.123456}])
        summary = asset_summary(result(), params, execution)
        before = json.dumps([params, execution, summary], allow_nan=False)
        row = project_history_row(summary, execution, symbol="SAN.MC", last_change="2026-01-03 00:00:00")
        values = row["values"]
        self.assertEqual(set(values), set(HISTORY_COLUMN_BY_KEY))
        self.assertEqual(values["symbol"], "SAN.MC")
        self.assertEqual(values["last_close"], 110)
        self.assertEqual(values["return_pct"], 4.123456)
        for key in ("momentum", "momentum_ema", "momentum_difference_pp"):
            self.assertEqual(values[key], technical[key])
        self.assertEqual(row["indicator_as_of"], execution["as_of"])
        self.assertEqual(row["momentum_period"], 2)
        self.assertEqual(values["closed"], 0)
        self.assertIsNone(values["profit_factor"])
        self.assertIsNone(values["win_rate_pct"])
        self.assertEqual(values["position"], "Dentro")
        self.assertEqual(values["stop_loss"], 95.123456)
        self.assertAlmostEqual(values["stop_distance"], 100 * (110 - 95.123456) / 110)
        self.assertEqual(row["positions"][0]["size"], 20)
        self.assertEqual(row["pending_signals"], ["VENTA"])
        self.assertEqual(values["last_change"], "2026-01-03 00:00:00")
        self.assertEqual(json.dumps([params, execution, summary], allow_nan=False), before)
        json.dumps(row, allow_nan=False)

    def test_directions_are_independent_of_sign_and_display_rounding(self):
        summary = {"history_indicators": dict(momentum=-1, momentum_ema=2,
                                             momentum_change_pp=0.000001,
                                             momentum_ema_change_pp=-0.000001)}
        row = project_history_row(summary, None, symbol="X")
        self.assertEqual(row["directions"], {"momentum": "up", "momentum_ema": "down"})
        summary["history_indicators"].update(momentum=0, momentum_change_pp=0,
                                             momentum_ema_change_pp=None)
        row = project_history_row(summary, None, symbol="X")
        self.assertEqual(row["values"]["momentum"], 0)
        self.assertEqual(row["directions"], {"momentum": "flat", "momentum_ema": None})

    def test_legacy_and_flat_positions_are_distinguished(self):
        legacy = project_history_row(asset_summary(result(), {}, None), None,
                                     symbol="OLD", last_change="-", legacy_position="Dentro")
        self.assertEqual(legacy["values"]["position"], "Dentro")
        self.assertFalse(legacy["position_accredited"])
        for key in ("last_close", "momentum", "stop_loss", "stop_distance", "last_change"):
            self.assertIsNone(legacy["values"][key])
        current = project_history_row(asset_summary(result(), {}, state()), state(), symbol="NEW",
                                      legacy_position="Dentro")
        self.assertTrue(current["position_accredited"])
        self.assertEqual(current["values"]["position"], "Fuera")
        self.assertEqual(current["positions"], [])
        self.assertIsNone(current["values"]["stop_loss"])

    def test_multiple_positions_do_not_invent_stop_or_distance(self):
        execution = state([{"tag": "T1", "size": 20, "stop": 95},
                           {"tag": "T2", "size": 10, "stop": 100}])
        row = project_history_row(asset_summary(result(), {}, execution), execution, symbol="X")
        self.assertEqual([p["size"] for p in row["positions"]], [20, 10])
        self.assertEqual([p["stop"] for p in row["positions"]], [95, 100])
        self.assertIsNone(row["values"]["stop_loss"])
        self.assertIsNone(row["values"]["stop_distance"])
        execution["open_positions"][1]["stop"] = 95
        row = project_history_row(asset_summary(result(), {}, execution), execution, symbol="X")
        self.assertEqual(row["values"]["stop_loss"], 95)
        self.assertAlmostEqual(row["values"]["stop_distance"], 100 * 15 / 110)

    def test_unavailable_or_misaligned_indicator_snapshot_is_not_rebuilt(self):
        close = pd.Series([100]*6, index=pd.date_range("2026-01-01", periods=6))
        params = {HISTORY_INDICATORS_KEY: capture_history_indicators(close, 2, 2),
                  "momentum_period": 2, "momentum_ema_period": 2}
        execution = dict(state(), as_of="2026-01-07T00:00:00")
        row = project_history_row(asset_summary(result(), params, execution), execution, symbol="X")
        self.assertIsNone(row["values"]["momentum"])
        self.assertIsNone(row["directions"]["momentum"])
        self.assertIsNone(row["indicator_as_of"])
