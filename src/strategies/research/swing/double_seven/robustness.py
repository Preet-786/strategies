"""Double seven ranked by return across ranking windows, reset schedules and costs."""

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from ...common import run as research
from ...common.backtest import portfolio, trade_stats
from . import strategy


def study():
    m, table = research.load(max(CACHE.glob(f"*-{END}")))
    bars = list(research.bars_by_stock(m, table))
    trades = research.all_trades(m, table, bars, strategy)["none"]
    start = int(m.days.searchsorted(research.START))
    priority = np.nan_to_num(m.turnover)
    rows = []
    for lookback in (6, 9, 12, 15):
        research.LOOKBACK = lookback
        for n in (5, 10):
            for months in (1, 3, 6, 12):
                chosen = research.basket_trades(
                    m, table, trades, by="return", n=n, months=months
                ).reset_index(drop=True)
                for cost in (0.002, 0.004):
                    equity, taken = portfolio(
                        chosen, m.mark, start, len(m.days),
                        slots=n, cost=cost, priority=priority,
                    )
                    stats = trade_stats(chosen.loc[taken], cost)
                    rows.append(
                        {"lookback": lookback, "n": n, "months": months, "cost": cost,
                         "trades": stats["trades"], "win": stats["win_rate"]}
                        | research.curve_stats(m, equity, start)
                    )
    pd.DataFrame(rows).to_csv(research.folder("double_seven") / "results/robustness.csv", index=False)


if __name__ == "__main__":
    study()
