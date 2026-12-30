"""The reversion setups inside each index, 2024-26, with and without the chosen filter."""

import numpy as np
import pandas as pd

from utils.backtesting.config import Settings
from utils.backtesting.membership import COUNTS, END, UNION
from utils.market_data import CACHE

from . import improve
from . import run as research

PERIODS = ("2024", "2025", "2026", "2024-26")


def universe_table(m, universe):
    cfg = Settings(universe=universe, membership=str(research.ROOT / "common/membership/membership.csv"), end=END)
    table = np.zeros((len(m.days), len(m.ids)), bool)
    dates = sorted(m.membership[m.membership.universe == universe].date.unique())
    for date in dates:
        table[m.days.searchsorted(date) :] = m.members(cfg, date)
    table[: m.days.searchsorted(dates[0])] = m.members(cfg, dates[0])
    return table


def main():
    snapshot = max(CACHE.glob(f"*-{END}"))
    m, _ = research.load(snapshot)
    splits, markets = improve.demergers(m, snapshot), improve.market_filters(m)
    priority = np.nan_to_num(m.turnover)
    rows = []
    for universe in [*COUNTS, UNION]:
        table = universe_table(m, universe)
        bars = list(research.bars_by_stock(m, table))
        for name in improve.STRATEGIES:
            module = research.strategy_module(name)
            built = improve.build(m, table, bars, module, splits, markets)
            for filter_ in ("none", "volume+market200"):
                for period in PERIODS:
                    rows.append(
                        {"universe": universe, "strategy": name, "filter": filter_, "period": period}
                        | improve.evaluate(m, built[filter_, "original"], period, priority)
                        | {"cagr_with_6pct_on_idle_cash": improve.evaluate(
                            m, built[filter_, "original"], period, priority, idle_rate=0.06)["cagr"]}
                    )
        print(universe, flush=True)
    pd.DataFrame(rows).to_csv(research.ROOT / "common/results/universes.csv", index=False)


if __name__ == "__main__":
    main()
