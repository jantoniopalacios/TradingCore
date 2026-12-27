"""HIST-02.4.2: contraste de instantaneas sin DB ni proveedores."""
import copy
import unittest

import pandas as pd

from scenarios.BacktestWeb.routes.graph_data import (
    INDICATOR_ABS_TOL, _graph_indicator_comparison, _run_graph_backtest,
)
from trading_engine.core.history_indicators import (
    HISTORY_INDICATORS_KEY, VALUE_KEYS, capture_history_indicators,
)


def snapshot(prices=(100, 100, 100, 100, 100), period=1, ema=2):
    close = pd.Series(prices, index=pd.date_range(
        "2026-12-24", periods=len(prices), freq="h"), dtype=float)
    return capture_history_indicators(close, period, ema)


def params(old):
    return {HISTORY_INDICATORS_KEY: old, "momentum_period": old["momentum_period"],
            "momentum_ema_period": old["momentum_ema_period"]}


def state(technical):
    return {"as_of": technical["as_of"]}


def compare(old, new):
    return _graph_indicator_comparison(params(old), state(old), new, state(new))


class TestGraphIndicatorsComparison(unittest.TestCase):
    def test_equal_snapshots_and_valid_zero_are_fully_comparable(self):
        old = snapshot()
        self.assertTrue(all(old[k] == 0 for k in VALUE_KEYS))
        new = dict(old)
        p, old_state, new_state = params(old), state(old), state(new)
        original = copy.deepcopy((p, old_state, new, new_state))
        self.assertEqual(_graph_indicator_comparison(p, old_state, new, new_state),
                         dict(status="match", compared=5, differences=[], unavailable=[]))
        self.assertEqual((p, old_state, new, new_state), original)

    def test_changed_prior_candle_detected_with_same_last_close_and_date(self):
        old = snapshot((100, 108, 105, 107, 110))
        new = snapshot((100, 108, 105, 109, 110))
        self.assertEqual(old["as_of"], new["as_of"])
        result = compare(old, new)
        self.assertEqual(result["status"], "different")
        self.assertEqual(result["compared"], 5)
        self.assertTrue(any("MOM (%)" in d for d in result["differences"]))
        self.assertEqual(result["unavailable"], [])

    def test_tolerance_is_stricter_than_display_rounding(self):
        old = snapshot()
        for delta, expected in ((INDICATOR_ABS_TOL / 2, "match"),
                                (INDICATOR_ABS_TOL * 2, "different")):
            with self.subTest(delta=delta):
                new = dict(old, momentum=delta, momentum_difference_pp=delta)
                self.assertEqual(compare(old, new)["status"], expected)

    def test_direction_change_detected_even_below_numeric_tolerance(self):
        old = dict(snapshot(), momentum_change_pp=INDICATOR_ABS_TOL / 10)
        new = dict(old, momentum_change_pp=-INDICATOR_ABS_TOL / 10)
        result = compare(old, new)
        self.assertEqual(result["status"], "different")
        self.assertTrue(any("direccion diferente" in d for d in result["differences"]))

    def test_legacy_and_missing_regenerated_are_unverifiable(self):
        old = snapshot()
        self.assertEqual(_graph_indicator_comparison({}, None, old, state(old))["status"],
                         "unverifiable")
        result = _graph_indicator_comparison(params(old), state(old), None, state(old))
        self.assertEqual(result["status"], "unverifiable")
        self.assertEqual(result["compared"], 0)

    def test_dates_and_periods_are_not_compared_as_equal_magnitudes(self):
        old = snapshot()
        for new in (dict(old, as_of="2026-12-24T05:00:00"),
                    dict(old, momentum_period=3), dict(old, momentum_ema_period=3)):
            with self.subTest(new=new):
                result = compare(old, new)
                self.assertEqual(result["status"], "unverifiable")
                self.assertEqual(result["compared"], 0)
                self.assertEqual(result["differences"], [])

    def test_accreditation_requires_matching_execution_dates_and_historical_periods(self):
        old = snapshot()
        for p, o, r in (
            (params(old), None, state(old)),
            (params(old), {"as_of": "2026-12-23T00:00:00"}, state(old)),
            (params(old), state(old), None),
            (params(old), state(old), {"as_of": "2026-12-23T00:00:00"}),
            (dict(params(old), momentum_period=2), state(old), state(old)),
            (dict(params(old), momentum_period=True), state(old), state(old)),
        ):
            with self.subTest(p=p, old_state=o, new_state=r):
                self.assertEqual(_graph_indicator_comparison(p, o, old, r)["status"],
                                 "unverifiable")

    def test_invalid_snapshots_not_coerced_to_zero(self):
        old = snapshot()
        for bad in (dict(old, momentum=float("nan")), dict(old, momentum_ema=True),
                    dict(old, momentum_difference_pp=99), dict(old, schema_version=2)):
            with self.subTest(bad=bad):
                self.assertEqual(compare(old, bad)["status"], "unverifiable")
                self.assertEqual(compare(bad, old)["status"], "unverifiable")

    def test_partial_and_all_missing_values_not_certified_as_match(self):
        partial = snapshot((100, 110, 121))
        result = compare(partial, partial)
        self.assertEqual(result["status"], "unverifiable")
        self.assertEqual(result["compared"], 4)
        self.assertEqual(len(result["unavailable"]), 1)
        self.assertIn("N/D", result["unavailable"][0])
        absent = snapshot((100,))
        result = compare(absent, absent)
        self.assertEqual(result["status"], "unverifiable")
        self.assertEqual(result["compared"], 0)
        self.assertEqual(len(result["unavailable"]), 5)

    def test_actual_difference_and_partial_absence_are_both_preserved(self):
        old = snapshot()
        new = dict(old, momentum=1., momentum_ema=None,
                   momentum_ema_change_pp=None, momentum_difference_pp=None)
        result = compare(old, new)
        self.assertEqual(result["status"], "different")
        self.assertEqual(result["compared"], 2)
        self.assertEqual(len(result["differences"]), 1)
        self.assertEqual(len(result["unavailable"]), 3)
        self.assertTrue(any("SQL=0.0, recalculado=N/D" in d for d in result["unavailable"]))

    def test_transport_returns_only_requested_symbol_and_validates_no_recalculation(self):
        a, b = snapshot(), snapshot((100, 110, 120, 115, 110))
        results = pd.DataFrame([{"Symbol": "A"}, {"Symbol": "B"}])
        results.attrs["history_indicators"] = {"A": a, "B": b}
        results.attrs["execution_states"] = {"A": state(a), "B": state(b)}
        bt, journal = object(), pd.DataFrame()
        calls = []

        def runner(*args):
            calls.append(args)
            return results, journal, {"A": bt, "B": object()}

        graph = _run_graph_backtest({}, None, {}, "A", runner, None)
        self.assertIs(graph[0], bt)
        self.assertEqual(graph[1]["Symbol"], "A")
        self.assertIs(graph[2], journal)
        self.assertEqual(graph[3], state(a))
        self.assertIs(graph[4], a)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][3], ["A"])

    def test_absence_of_snapshot_does_not_prevent_graph(self):
        results = pd.DataFrame([{"Symbol": "A"}])
        bt = object()
        graph = _run_graph_backtest({}, None, {}, "A",
                                    lambda *args: (results, pd.DataFrame(), {"A": bt}), None)
        self.assertIs(graph[0], bt)
        self.assertIsNone(graph[3])
        self.assertIsNone(graph[4])
