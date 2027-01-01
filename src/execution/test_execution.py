"""Regression checks for historical fill corrections and completed-week exits."""

from datetime import date
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bson.decimal128 import Decimal128
from streamlit.testing.v1 import AppTest

from execution.ledger import price
from execution.scanner import Scan, completed_sunday, reset_schedule
from strategies.nse_weekly_volume_momentum.strategy import configuration
from utils.backtesting.rules import Policy


def test_saved_and_current_reports_can_show_downloads_together():
    ui = AppTest.from_string(
        """
from execution.staggered_monthly_momentum import show_plan
report = {"month": "2027-01", "signal": "2026-12-31", "mode": "manual",
          "cost_bps": 20, "contribution_inr": 0, "cash_inr": 0, "value_inr": 0,
          "ranked_count": 0, "top3": [], "orders": [], "holdings": []}
state = {"executed": "2027-01-01"}
show_plan(report, state)
show_plan(report, state, key_prefix="saved-momentum-execution")
"""
    ).run()
    assert not ui.exception


def test_price_rejects_nonpositive_and_out_of_range_values():
    assert str(price("123.45")) == "123.45"
    for invalid in ("0", "-1", "NaN", "Infinity", "1e99999"):
        with pytest.raises(ValueError, match="finite positive"):
            price(invalid)


def test_sunday_and_reset_boundary():
    assert completed_sunday(date(2026, 12, 26)) == pd.Timestamp("2026-12-20")
    assert completed_sunday(date(2026, 12, 27)) == pd.Timestamp("2026-12-27")
    dates = reset_schedule(pd.Timestamp("2027-02-01"))
    assert dates[-1] == pd.Timestamp("2027-02-01")


def test_peak_exit_uses_adjusted_fill_and_excludes_incomplete_week(tmp_path):
    weeks = pd.DatetimeIndex(["2026-12-13", "2026-12-20", "2026-12-27"])
    days = pd.DatetimeIndex(["2026-12-11", "2026-12-14", "2026-12-18", "2026-12-24"])

    def frame(values):
        return pd.DataFrame({"id": values}, index=weeks)

    m = SimpleNamespace(
        ids=pd.Index(["id"]),
        weeks=weeks,
        days=days,
        wi=np.array([0, 1, 1, 2]),
        high=np.array([[52.0], [56.0], [60.0], [72.0]]),
        scale=np.full((4, 1), 0.5),
        traded=np.full((4, 1), True),
        w={
            "close": frame([52, 56, 60]),
            "ema10": frame([52, 54, 62]),
            "ema21": frame([48, 50, 58]),
            "rvol": frame([1.0, 1.0, 1.0]),
            "entry": frame([False, True, False]),
            "exit": frame([False] * 3),
            "atr": frame([1.0] * 3),
        },
        regime=pd.DataFrame({"state": ["neutral"] * 3}, index=weeks),
    )
    policy = Policy(m, configuration(tmp_path / "members.csv"))
    scan = Scan(
        m,
        policy,
        date(2026, 12, 26),
        weeks[1],
        pd.DatetimeIndex([]),
        pd.DataFrame(),
        None,
    )
    trade = {
        "stock_id": "id",
        "entry_date": "2026-12-14",
        "entry_price": Decimal128("100"),
    }
    assert scan.exit_signal(trade) == ("Hold", None)
    scan.as_of = date(2026, 12, 27)
    scan.week_end = weeks[2]
    assert scan.exit_signal(trade) == (
        "Weekly close below EMA10 after a 25% gain",
        date(2026, 12, 27),
    )
    trade["entry_price"] = Decimal128("125")
    assert scan.exit_signal(trade) == ("Hold", None)
