"""2026 return of every stock in the 750: the price itself, and trading its candlestick signals."""

import numpy as np
import pandas as pd

from utils.backtesting.config import Settings
from utils.backtesting.membership import COUNTS, END

from ...common import run as research
from ...common.backtest import net_return
from ...common.universes import universe_table
from .study import COST, OUT, load, pattern_trades
from .study import CONTROL

YEAR_START = pd.Timestamp("2026-01-01")


def main():
    m, _, stocks, names = load()
    last = len(m.days) - 1
    first = int(m.days.searchsorted(YEAR_START))
    tables = {u: universe_table(m, u)[last] for u in ["COMBINED", *COUNTS]}
    # One combined signal: any of the patterns, one position per stock, 10-session hold.
    for s in stocks:
        s["signals"]["any pattern"] = np.logical_or.reduce([s["signals"][n] for n in names])
        s["floors"]["any pattern"] = s["floors"]["hammer"]
    t = pattern_trades(m, stocks, "any pattern", "any", "any", "hold 10")
    t = t[t.entry >= first].copy()
    closed = t.exit >= 0
    t["r"] = net_return(t.entry_price, t.exit_price.where(closed, pd.Series(m.mark[last, t.stock], index=t.index)), COST)
    by_stock = t.groupby("stock").r.agg(
        pattern_trades="size", pattern_win_rate=lambda x: (x > 0).mean(),
        pattern_avg_per_trade="mean", pattern_return=lambda x: (1 + x).prod() - 1,
    )
    rows = []
    for j in np.flatnonzero(tables["COMBINED"]):
        close = pd.Series(m.close[:, j], index=m.days).dropna()
        year = close[close.index >= YEAR_START]
        before = close[close.index < YEAR_START]
        if year.empty:
            continue
        base = before.iloc[-1] if len(before) else year.iloc[0]
        path = pd.concat([pd.Series([base]), year])
        stats = by_stock.loc[j].to_dict() if j in by_stock.index else {"pattern_trades": 0}
        rows.append(
            {
                "symbol": m.symbols.iat[last, j],
                "index": next((u for u in ("NIFTY_MIDCAP_150", "NIFTY_SMALLCAP_250", "NIFTY_MICROCAP_250", "NIFTY_500") if tables[u][j]), "-"),
                "from": (before.index[-1] if len(before) else year.index[0]).date(),
                "close": m.raw_close[m.days.get_loc(year.index[-1]), j],
                "price_return": year.iloc[-1] / base - 1,
                "max_drawdown": 1 - (path / path.cummax()).min(),
                "biggest_day": path.pct_change().max(),
                "listed_in_2026": before.empty,
            }
            | stats
        )
    out = pd.DataFrame(rows).sort_values("price_return", ascending=False)
    out.to_csv(OUT / "stock_returns_2026.csv", index=False)


if __name__ == "__main__":
    main()
