import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from strategies.staggered_monthly_momentum.runner import load_prices, membership, run
from strategies.staggered_monthly_momentum.strategy import (
    STRATEGY_ID,
    adjust,
    allocate,
    signals,
    targets,
)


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


class TestStaggeredMonthlyMomentum(unittest.TestCase):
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

    def test_manual_override_records_entered_symbol_quantity_and_price(self):
        report, draft = run(
            self.frame,
            self.members,
            self.day,
            execute_on=self.open,
            bps=0,
            contribution=1_200_000,
            prepare_execution=True,
        )
        edits = draft.rows()
        edits[0].update(buy_symbol="S4", buy_shares=10, buy_price=123.45)
        for row in edits[1:]:
            row["buy_shares"] = 0
        recorded, state = draft.execute(report, edits)
        self.assertEqual(recorded["contribution_inr"], 12000)
        self.assertEqual(recorded["mode"], "manual")
        self.assertEqual(recorded["cash_inr"], 10765.50)
        self.assertEqual(recorded["orders"][0]["price_inr"], 123.45)
        self.assertEqual(state["batches"]["01"][0]["id"], "4")
        self.assertEqual(state["batches"]["01"][0]["qty"], 10)
        self.assertEqual(state["fills"], recorded["orders"])
        edits[0]["buy_shares"] = 200
        with self.assertRaisesRegex(ValueError, "insufficient cash"):
            draft.execute(report, edits)
        self.assertEqual(draft.previous["01"][0]["qty"], 0)

    def test_manual_execution_uses_signal_close_when_session_is_unavailable(self):
        before_open = self.frame[self.frame.date <= self.day]
        with self.assertRaisesRegex(ValueError, "2027-01-01 execution session"):
            run(before_open, self.members, self.day, execute_on=self.open)
        report, draft = run(
            before_open,
            self.members,
            self.day,
            execute_on=self.open,
            bps=0,
            contribution=1_200_000,
            prepare_execution=True,
        )
        self.assertEqual(report["price_reference"], "signal_close")
        self.assertFalse(draft.has_opening_prices)
        self.assertEqual(report["orders"][0]["price_inr"], 150)
        edits = draft.rows()
        edits[0].update(buy_symbol="S4", buy_shares=10, buy_price=123.45)
        for row in edits[1:]:
            row["buy_shares"] = 0
        recorded, state = draft.execute(report, edits)
        self.assertEqual(recorded["cash_inr"], 10765.5)
        self.assertEqual(recorded["price_reference"], "signal_close")
        self.assertEqual(state["executed"], "2027-01-01")
        self.assertEqual(state["fills"][0]["price_inr"], 123.45)

    def test_manual_draft_uses_available_opens_and_marks_missing_ones(self):
        prices = self.frame[
            (self.frame.date < self.open)
            | ((self.frame.date == self.open) & (self.frame.symbol == "S0"))
        ]
        report, draft = run(
            prices,
            self.members,
            self.day,
            execute_on=self.open,
            prepare_execution=True,
        )
        self.assertEqual(report["price_reference"], "mixed")
        self.assertTrue(draft.has_opening_prices)
        self.assertEqual(draft.missing_opening_prices, ("S1", "S2"))
        self.assertEqual(
            [order["price_inr"] for order in report["orders"]], [100, 140, 130]
        )

    def test_early_manual_draft_adjusts_existing_shares_for_known_split(self):
        _, prior = run(self.frame, self.members, self.day, execute_on=self.open, bps=0)
        day = pd.Timestamp("2027-01-31")
        report, draft = run(
            self.frame[self.frame.date <= day],
            self.members,
            day,
            prior,
            day + pd.offsets.Day(),
            bps=0,
            prepare_execution=True,
            session_factors={"0": 0.5},
        )
        self.assertEqual(draft.previous["01"][0]["qty"], 200)
        self.assertEqual(draft.quotes["0"]["open"], 77.5)
        self.assertEqual(report["price_reference"], "signal_close")

    def test_skipping_contribution_still_rebalances_with_manual_fills(self):
        _, previous = run(self.frame, self.members, self.day, None, self.open, bps=0)
        day = pd.Timestamp("2027-01-31")
        self.frame.loc[
            (self.frame.date == day) & (self.frame.symbol == "S0"), "close"
        ] = 50
        report, draft = run(
            self.frame,
            self.members,
            day,
            previous,
            day + pd.offsets.Day(),
            bps=0,
            contribution=0,
            prepare_execution=True,
        )
        edits = draft.rows()
        replacement = next(row for row in edits if row["held_symbol"] == "S0")
        replacement.update(sell_price=90, buy_symbol="S4", buy_shares=80, buy_price=100)
        recorded, state = draft.execute(report, edits)
        self.assertEqual(state["month"], "2027-02")
        self.assertEqual(recorded["contribution_inr"], 0)
        self.assertEqual(recorded["cash_inr"], 1000)
        self.assertEqual([fill["side"] for fill in recorded["orders"]], ["SELL", "BUY"])
        self.assertEqual(
            state["batches"]["01"][0], {"id": "4", "qty": 80, "cash": 100_000}
        )
        self.assertTrue(all(slot["qty"] == 0 for slot in state["batches"]["02"]))

    def test_reject_repeated_or_skipped_month(self):
        _, state = run(self.frame, self.members, self.day, None, self.open)
        for day in [self.day, pd.Timestamp("2027-02-28")]:
            with self.assertRaisesRegex(ValueError, "previous month"):
                run(self.frame, self.members, day, state)

    def test_continues_from_state_saved_before_rename(self):
        _, state = run(self.frame, self.members, self.day, None, self.open)
        state["strategy"] = "staggered_c6"
        day = pd.Timestamp("2027-01-31")
        _, updated = run(self.frame, self.members, day, state, day + pd.offsets.Day())
        self.assertEqual(updated["strategy"], STRATEGY_ID)
        self.assertEqual(updated["month"], "2027-02")
        self.assertEqual(updated["batches"]["01"], state["batches"]["01"])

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

    def test_mongodb_membership_keeps_only_equity_series(self):
        with patch("strategies.staggered_monthly_momentum.runner.connect") as connect:
            db = connect.return_value
            db.IndexConstituentsMonthly.find_one.return_value = {
                "asOf": self.day.to_pydatetime(),
                "members": [
                    {"symbol": "A", "series": "EQ"},
                    {"symbol": "B", "series": "BE"},
                    {"symbol": "C", "series": "BZ"},
                    {"symbol": "REIT", "series": "RR"},
                ],
            }
            self.assertEqual(membership(None, self.day), {"A", "B", "C"})
            db.IndexConstituentsMonthly.find_one.assert_called_once_with(
                {
                    "index": "NIFTY_500",
                    "month": "2026-12",
                },
                {"captures": 1, "asOf": 1, "members": 1},
            )
            db.IndexConstituentsMonthly.find_one.return_value = None
            with self.assertRaisesRegex(ValueError, "No Nifty 500 monthly snapshot"):
                membership(None, self.day)
