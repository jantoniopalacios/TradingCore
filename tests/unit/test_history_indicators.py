import json
import unittest

import numpy as np
import pandas as pd

from trading_engine.core.history_indicators import (
    HISTORY_INDICATORS_KEY, capture_history_indicators, stored_history_indicators,
)
from trading_engine.indicators.Filtro_Momentum import momentum_ema, momentum_roc


def closes(values, **kwargs):
    return pd.Series(values, index=pd.date_range("2026-01-01", periods=len(values), **kwargs),
                     dtype=float)


class TestHistoryIndicators(unittest.TestCase):
    def test_matches_graph_functions_and_effective_periods(self):
        close = closes([100, 110, 108, 116, 121, 115, 132], freq="h", tz="Europe/Madrid")
        before = close.copy()
        snapshot = capture_history_indicators(close, 3, 2)
        mom = momentum_roc(close, 3)
        ema = momentum_ema(mom, 2)
        self.assertEqual(snapshot["as_of"], close.index[-1].isoformat())
        self.assertEqual(snapshot["momentum_period"], 3)
        self.assertEqual(snapshot["momentum_ema_period"], 2)
        self.assertEqual(snapshot["momentum"], mom[-1])
        self.assertEqual(snapshot["momentum_ema"], ema[-1])
        self.assertEqual(snapshot["momentum_change_pp"], mom[-1] - mom[-2])
        self.assertEqual(snapshot["momentum_ema_change_pp"], ema[-1] - ema[-2])
        self.assertEqual(snapshot["momentum_difference_pp"], mom[-1] - ema[-1])
        pd.testing.assert_series_equal(close, before)
        self.assertEqual(stored_history_indicators({HISTORY_INDICATORS_KEY: json.loads(
            json.dumps(snapshot, allow_nan=False)
        )}), snapshot)

    def test_zero_is_valid_and_not_unknown(self):
        snapshot = capture_history_indicators(closes([100] * 5), 1, 2)
        for key in ("momentum", "momentum_ema", "momentum_change_pp",
                    "momentum_ema_change_pp", "momentum_difference_pp"):
            self.assertEqual(snapshot[key], 0.0)

    def test_warmup_and_partial_coverage(self):
        cases = [
            ([100], None, None, None, None, None),
            ([100, 110], 10.0, None, None, None, None),
            ([100, 110, 121], 10.0, 10.0, 0.0, None, 0.0),
        ]
        for prices, mom, ema, change, ema_change, difference in cases:
            with self.subTest(prices=prices):
                snapshot = capture_history_indicators(closes(prices), 1, 2)
                for key, expected in zip(("momentum", "momentum_ema", "momentum_change_pp",
                                          "momentum_ema_change_pp", "momentum_difference_pp"),
                                         (mom, ema, change, ema_change, difference)):
                    actual = snapshot[key]
                    if expected is None:
                        self.assertIsNone(actual)
                    else:
                        self.assertAlmostEqual(actual, expected)
                self.assertEqual(stored_history_indicators({HISTORY_INDICATORS_KEY: snapshot}), snapshot)

    def test_does_not_skip_missing_previous_or_final_candle(self):
        snapshot = capture_history_indicators(closes([100, 110, np.nan, 120, 132]), 1, 2)
        self.assertAlmostEqual(snapshot["momentum"], 10)
        self.assertIsNone(snapshot["momentum_ema"])
        self.assertIsNone(snapshot["momentum_change_pp"])
        self.assertIsNone(snapshot["momentum_difference_pp"])

        for price in (np.nan, np.inf, -np.inf, 0, -1):
            with self.subTest(price=price):
                close = closes([100, 110, 120, 130, price])
                snapshot = capture_history_indicators(close, 1, 2)
                self.assertEqual(snapshot["as_of"], close.index[-1].isoformat())
                for key in ("momentum", "momentum_ema", "momentum_change_pp",
                            "momentum_ema_change_pp", "momentum_difference_pp"):
                    self.assertIsNone(snapshot[key])
                json.dumps(snapshot, allow_nan=False)

    def test_rejects_empty_undated_unordered_or_duplicate_candles(self):
        duplicate = closes([100, 110])
        duplicate.index = pd.DatetimeIndex([duplicate.index[0]] * 2)
        missing_date = closes([100, 110])
        missing_date.index = pd.DatetimeIndex([missing_date.index[0], pd.NaT])
        for bad in (closes([]), pd.Series([100, 110]), closes([100, 110])[::-1],
                    duplicate, missing_date):
            with self.subTest(close=bad):
                with self.assertRaises(ValueError):
                    capture_history_indicators(bad, 1, 2)

    def test_legacy_and_invalid_snapshots_are_not_interpreted(self):
        self.assertIsNone(stored_history_indicators({}))
        self.assertIsNone(stored_history_indicators(None))
        snapshot = capture_history_indicators(closes([100, 110, 130, 125]), 1, 2)
        for key, bad in (
            ("schema_version", True), ("schema_version", 2),
            ("as_of", "NaT"), ("as_of", "2026-01-01"), ("as_of", "invalid"),
            ("momentum_period", False), ("momentum_period", 0), ("momentum_ema_period", "2"),
            ("momentum", float("nan")), ("momentum_ema", float("inf")),
            ("momentum_change_pp", "1.5"), ("momentum_ema_change_pp", True),
            ("momentum_difference_pp", 999.0),
        ):
            with self.subTest(key=key, bad=bad):
                self.assertIsNone(stored_history_indicators({
                    HISTORY_INDICATORS_KEY: dict(snapshot, **{key: bad})
                }))
        for key in snapshot:
            self.assertIsNone(stored_history_indicators({
                HISTORY_INDICATORS_KEY: {k: v for k, v in snapshot.items() if k != key}
            }))
