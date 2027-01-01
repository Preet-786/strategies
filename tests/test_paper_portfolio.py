from test_fetch import DatabaseCase

from execution.paper_portfolio import (
    latest_portfolio,
    portfolio_history,
    record_execution,
)
from strategies.staggered_monthly_momentum.strategy import STRATEGY_ID


def run(month, shares):
    holding = {"stockId": "A", "symbol": "A", "shares": shares, "weight_pct": 100.0}
    fill = {"symbol": "A", "side": "BUY", "shares": shares, "price_inr": 100.0}
    return (
        {
            "month": month,
            "mode": "manual",
            "holdings": [holding],
            "cash_inr": 0.0,
            "orders": [fill],
        },
        {"month": month, "strategy": STRATEGY_ID, "executed": f"{month}-01"},
    )


class PaperPortfolio(DatabaseCase):
    def test_append_saves_holdings_and_history_and_rejects_stale_drafts(self):
        january = run("2027-01", 10)
        february = run("2027-02", 15)
        self.assertEqual(latest_portfolio(self.db), (0, None))
        record_execution(self.db, *january, expected_revision=0)
        with self.assertRaisesRegex(ValueError, "portfolio has changed"):
            record_execution(self.db, *january, expected_revision=0)
        with self.assertRaisesRegex(ValueError, "portfolio has changed"):
            record_execution(self.db, *run("2027-03", 20), expected_revision=1)
        record_execution(self.db, *february, expected_revision=1)
        with self.assertRaisesRegex(ValueError, "portfolio has changed"):
            record_execution(self.db, *february, expected_revision=1)
        revision, latest = latest_portfolio(self.db)
        self.assertEqual(revision, 2)
        self.assertEqual(latest["state"], february[1])
        self.assertEqual(latest["report"]["orders"], february[0]["orders"])
        self.assertEqual(
            [row["month"] for row in portfolio_history(self.db)], ["2027-02", "2027-01"]
        )
        self.assertEqual(
            self.db.ExecutionPaperPortfolios.find_one()["holdings"][0]["shares"], 15
        )
