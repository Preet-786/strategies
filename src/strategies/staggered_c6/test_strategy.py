import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from strategies.staggered_c6.runner import load_prices, membership, run
from strategies.staggered_c6.strategy import adjust, allocate, signals, targets


def fixture(count=5):
    rows = []
    for n, day in enumerate(pd.date_range("2026-02-28", periods=23, freq="ME")):
        for j in range(count):
            symbol = f"S{j}"
            close = 100 + n * max(0, 5 - j)
            rows.append((day, str(j), symbol, close, 100, 1, 200, 200, 90))
            if n >= 10:
                opening = day + pd.offsets.Day()
                rows.append((opening, str(j), symbol, 100, 100, 1, 200, 110, 90))
    return pd.DataFrame(
        rows,
        columns=[
            "date",
            "stockId",
            "symbol",
            "close",
            "open",
            "adjFactor",
            "volume",
            "high",
            "low",
        ],
    )


class TestC6(unittest.TestCase):
    def setUp(self):
        self.frame = fixture()
        self.members = set(self.frame.symbol)
        self.day = pd.Timestamp("2026-12-31")
        self.open = self.day + pd.offsets.Day()

    def test_signal_and_lookahead(self):
        self.frame.loc[self.frame.date > self.day, "close"] = 1
        report, state = run(self.frame, self.members, self.day)
        self.assertIsNone(state)
        self.assertEqual([s["symbol"] for s in report["top3"]], ["S0", "S1", "S2"])
        self.assertEqual(report["top3"][0]["momentum_pct"], 50)
        self.assertLessEqual(report["value_inr"], 30000)
        self.assertTrue(all(isinstance(o["shares"], int) for o in report["orders"]))

    def test_first_anniversary(self):
        state = None
        for n in range(13):
            day = self.day + pd.offsets.MonthEnd(n)
            old = state
            report, state = run(
                self.frame, self.members, day, state, day + pd.offsets.Day(), bps=0
            )
            self.assertEqual(report["value_inr"], 30000 * (n + 1))
            self.assertEqual(len(report["orders"]), 3)
            self.assertEqual([o["shares"] for o in report["orders"]], [100] * 3)
            json.dumps((report, state))
        self.assertEqual(len(state["batches"]), 12)
        self.assertEqual(state["batches"]["02"], old["batches"]["02"])
        self.assertEqual(state["batches"]["01"][0]["qty"], 200)

    def test_exit_and_net_across_batches(self):
        _, state = run(self.frame, self.members, self.day, None, self.open)
        day = pd.Timestamp("2027-01-31")
        self.frame.loc[
            (self.frame.date == day) & (self.frame.symbol == "S0"), "close"
        ] = 50
        report, new = run(self.frame, self.members, day, state, day + pd.offsets.Day())
        prior = state["batches"]["01"]
        updated = new["batches"]["01"]
        self.assertEqual(prior[1:], updated[1:])
        self.assertEqual(updated[0]["id"], "3")
        self.assertEqual(report["orders"][0]["side"], "SELL")
        self.assertEqual(sum(o["symbol"] == "S3" for o in report["orders"]), 1)
        self.assertLess(report["value_inr"], 60000)

    def test_cash_and_strict_trend(self):
        above, ranking, _ = signals(
            {"A": [100] * 11, "B": [100] * 10 + [110]}, {"A", "B"}, set()
        )
        self.assertEqual(ranking, ["B"])
        empty = [{"id": None, "qty": 0, "cash": 0}] * 3
        selected = targets(empty, True, above, ranking)
        self.assertEqual(selected, ["B", None, None])
        result = allocate(empty, selected, True, lambda _: 2_000_000, 20)
        self.assertEqual(sum(r["cash"] for r in result), 3_000_000)

    def test_reject_repeated_or_skipped_month(self):
        _, state = run(self.frame, self.members, self.day, None, self.open)
        for day in [self.day, pd.Timestamp("2027-02-28")]:
            with self.assertRaisesRegex(ValueError, "previous month"):
                run(self.frame, self.members, day, state)

    def test_split_and_fraction(self):
        batches = {"01": [{"id": "x", "qty": 3, "cash": 20}]}
        adjust(batches, lambda _: (0.5, 1))
        self.assertEqual(batches["01"][0]["qty"], 6)
        with self.assertRaises(ValueError):
            adjust(batches, lambda _: (4, 1))

    def test_blocked_or_incomplete(self):
        self.frame.loc[self.frame.date == self.open, "high"] = 90
        with self.assertRaisesRegex(ValueError, "blocked"):
            run(self.frame, self.members, self.day, None, self.open)
        with self.assertRaisesRegex(ValueError, "coverage"):
            run(self.frame, self.members | {"MISSING"}, self.day)

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            fixture(500).to_parquet(path / "prices.parquet")
            source = path / "members.csv"
            pd.DataFrame({"Symbol": [f"S{i}" for i in range(500)]}).to_csv(
                source, index=False
            )
            report, _ = run(
                load_prices(path, None, None), membership(source, self.day), self.day
            )
            self.assertEqual(report["ranked_count"], 5)
