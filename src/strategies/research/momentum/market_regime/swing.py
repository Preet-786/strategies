"""The reversion setups, each index filtered by its own regime."""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from ...common import improve, universes
from ...common import run as research
from .states import INDEXES, weekly_states

OUT = Path(__file__).with_name("results")
UNIVERSES = {
    "Nifty 500": "NIFTY_500",
    "Midcap 150": "NIFTY_MIDCAP_150",
    "Smallcap 250": "NIFTY_SMALLCAP_250",
    "Microcap 250": "NIFTY_MICROCAP_250",
}
FILTERS = {
    "no filter": (),
    "30-week bull": ("30-week trend",),
    "above SMA200": ("above SMA200",),
    "above SMA50": ("above SMA50",),
}


def main():
    snapshot = max(CACHE.glob(f"*-{END}"))
    m, _ = research.load(snapshot)
    splits = improve.demergers(m, snapshot)
    priority = np.nan_to_num(m.turnover)
    improve.FILTERS, improve.EXITS = FILTERS, {"original": {}}
    rows = []
    for index, universe in UNIVERSES.items():
        table = universes.universe_table(m, universe)
        bars = list(research.bars_by_stock(m, table))
        states = weekly_states(m, m.indices[INDEXES[index]])
        # State of the last completed week at each signal close.
        completed = np.where(
            pd.Series(m.wi).shift(-1).to_numpy() != m.wi, m.wi, m.wi - 1
        ).clip(min=0)
        markets = {k: (v.to_numpy() == "bull")[completed] for k, v in states.items()}
        for name in improve.STRATEGIES:
            module = research.strategy_module(name)
            built = improve.build(m, table, bars, module, splits, markets)
            for filter_ in FILTERS:
                for period in universes.PERIODS:
                    rows.append(
                        {"index": index, "strategy": name, "filter": filter_, "period": period}
                        | improve.evaluate(m, built[filter_, "original"], period, priority)
                    )
        print(index, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "swing.csv", index=False)


if __name__ == "__main__":
    main()
