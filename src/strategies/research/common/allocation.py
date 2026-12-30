"""Which signals to buy when there are more than free slots, and how many slots to run."""

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from . import improve
from . import run as research


def priorities(m):
    close = pd.DataFrame(m.close)
    volume = pd.DataFrame(m.volume)
    rvol = volume / volume.shift().rolling(20, min_periods=15).mean()
    mean20 = close.rolling(20, min_periods=15).mean()
    month6 = pd.DataFrame(m.mark).pct_change(126, fill_method=None)
    return {
        "most liquid": np.nan_to_num(m.turnover),
        "highest volume": np.nan_to_num(rvol.to_numpy()),
        "furthest below SMA20": np.nan_to_num((1 - close / mean20).to_numpy(), nan=-1.0),
        "strongest 6 months": np.nan_to_num(month6.to_numpy(), nan=-1.0),
    }


def main():
    snapshot = max(CACHE.glob(f"*-{END}"))
    m, members = research.load(snapshot)
    table = improve.liquid_table(m, members)
    bars = list(research.bars_by_stock(m, table))
    splits, markets = improve.demergers(m, snapshot), improve.market_filters(m)
    orders = priorities(m)
    rows = []
    for name in improve.STRATEGIES:
        module = research.strategy_module(name)
        built = improve.build(m, table, bars, module, splits, markets)
        for filter_ in ("none", "volume+market200"):
            for order, priority in orders.items():
                for slots in (5, 10, 20):
                    for period in improve.PERIODS:
                        rows.append(
                            {"strategy": name, "filter": filter_, "buy_first": order,
                             "slots": slots, "period": period}
                            | improve.evaluate(m, built[filter_, "original"], period, priority, slots)
                            | {"cagr_with_6pct_on_cash": improve.evaluate(
                                m, built[filter_, "original"], period, priority, slots, 0.06)["cagr"]}
                        )
        print(name, flush=True)
    pd.DataFrame(rows).to_csv(research.ROOT / "common/results/allocation.csv", index=False)


if __name__ == "__main__":
    main()
