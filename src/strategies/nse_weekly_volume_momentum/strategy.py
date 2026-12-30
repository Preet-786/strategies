"""Configuration for the selected Combined 750 strategy."""

from datetime import date
from pathlib import Path
from typing import Literal

from utils.backtesting.config import Settings
from utils.backtesting.membership import END, UNION

STRATEGY_ID = "nse_weekly_volume_momentum"
DISPLAY_NAME = "NSE Weekly Volume Momentum"
# A stable storage key preserves positions recorded before the rename.
LEDGER_KEY = "combined_750_weekly"

DEFAULT_START = date(2024, 2, 1)
DEFAULT_END = date.fromisoformat(END)
PriceFilter = Literal["point_in_time", "latest"]


def configuration(
    membership: Path,
    *,
    start: date = DEFAULT_START,
    end: date = DEFAULT_END,
    capital: float = 1_000_000,
    cost: float = 0.002,
    price_filter: PriceFilter = "point_in_time",
) -> Settings:
    """Use EMA21 for historical ranking and the selected overlays for forward exits."""
    return Settings(
        experiment_id=STRATEGY_ID,
        start=start,
        end=end,
        universe=UNION,
        membership=str(membership),
        lookback_months=18,
        rebalance_months=6,
        top_n=5,
        min_price=20,
        capital=capital,
        cost=cost,
        price_filter=price_filter,
        filters=["volume"],
        volume_multiple=1.25,
        exit="profit_lock",
        take_profit=0.25,
        volume_exit="surge",
        exit_volume_multiple=2,
    )
