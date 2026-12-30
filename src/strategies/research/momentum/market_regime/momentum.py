"""The weekly momentum strategy with a market regime laid over it, over 12 start months."""

from pathlib import Path

import numpy as np
import pandas as pd

from strategies.nse_weekly_volume_momentum.strategy import configuration
from utils.backtesting.analytics import metrics
from utils.backtesting.engine import run
from utils.backtesting.market import Market
from utils.backtesting.membership import END, memberships
from utils.backtesting.ranking_cache import cached_ranker
from utils.market_data import CACHE

from .states import INDEXES, weekly_states

OUT = Path(__file__).with_name("results")
ACTIONS = {
    "block_bear": "No new buys in bear",
    "bull_only": "New buys only in bull",
    "bear_exit": "Sell all in bear",
    "scaled": "Half size neutral, sell all in bear",
}


def main():
    snapshot = max(CACHE.glob(f"*-{END}"))
    members = memberships(snapshot, OUT / "membership")
    m = Market.load(snapshot, configuration(members))
    original = m.regime
    rank = cached_ranker(m)
    variants = [("None", "-", None, original.state)]
    for index, name in INDEXES.items():
        for definition, state in weekly_states(m, m.indices[name]).items():
            for mode in ACTIONS:
                # A two-state definition has no neutral weeks, so some actions coincide.
                if definition != "30-week trend" and mode not in ("block_bear", "bear_exit"):
                    continue
                variants.append((index, definition, mode, state))
    rows = []
    for index, definition, mode, state in variants:
        m.regime = original.assign(state=state.to_numpy())
        for start in pd.date_range("2024-02-01", "2025-01-01", freq="MS"):
            cfg = configuration(members, start=start.date()).variant(regime=mode)
            result = run(m, cfg, ranker=rank)
            k = metrics(result, cfg)
            t = result.trades
            returns = t.trade_return if len(t) else pd.Series(dtype=float)
            years = result.equity.equity.groupby(result.equity.index.year).last()
            years = years / years.shift(fill_value=cfg.capital) - 1
            rows.append(
                {
                    "index": index,
                    "definition": definition,
                    "action": ACTIONS.get(mode, "No filter"),
                    "start": start.date(),
                    "trades": len(t),
                    "win_rate": (t.pnl > 0).mean() if len(t) else np.nan,
                    "avg_return_per_trade": returns.mean(),
                    "avg_win": returns[returns > 0].mean(),
                    "avg_loss": returns[returns <= 0].mean(),
                    "holding_days": k.get("holding_days"),
                    "total_return": k["total_return"],
                    "cagr": k["cagr"],
                    "max_drawdown": k["max_drawdown"],
                    "sharpe": k["sharpe"],
                    "exposure": k["exposure"],
                    "final_of_10_lakh": k["final"],
                    **{f"return_{y}": v for y, v in years.items()},
                }
            )
        print(index, definition, mode, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "momentum.csv", index=False)
    m.regime = original
    # How often each state was on, during the test window.
    window = m.weeks >= pd.Timestamp("2024-01-01")
    share = []
    for index, name in INDEXES.items():
        for definition, state in weekly_states(m, m.indices[name]).items():
            s = state[window]
            share.append(
                {"index": index, "definition": definition, "bull": (s == "bull").mean(),
                 "neutral": (s == "neutral").mean(), "bear": (s == "bear").mean(),
                 "switches": int((s != s.shift()).sum() - 1)}
            )
    pd.DataFrame(share).to_csv(OUT / "states.csv", index=False)


if __name__ == "__main__":
    main()
