"""Each month, trade only the top n stocks by their closed trades of the previous m months."""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from ...common import improve
from ...common import run as research
from ...common.backtest import COLUMNS, net_return, portfolio, stock_trades
from ..candlestick import study as candles

OUT = Path(__file__).with_name("results")
NS = (5, 10, 15, 20)
MS = tuple(range(1, 13))
RANKS = ("win_rate", "avg_return")
YEARS = (2023, 2024, 2025, 2026)
MIN_TRADES, COST = 2, research.COST
ALL_SETUPS, ANY_PATTERN = "all swing+momentum setups", "any candlestick pattern"


def setup_trades(m, table, bars, splits, name):
    module = research.strategy_module(name)
    rows = []
    for j, day, b in bars:
        entry, exit_ = module.signals(b)
        ok = entry.to_numpy() & table[day, j] & (m.raw_close[day, j] > research.MIN_PRICE)
        for e in splits.get(j, []):
            ok &= ~((day >= e) & (day <= e + 20))
        arrays = [b[c].to_numpy() for c in ("open", "high", "low", "close")]
        for t in stock_trades(day, *arrays, ok, exit_.to_numpy(), **module.OPTIONS):
            left = t[1] if t[1] >= 0 else len(m.days) - 1
            if not any(t[0] < e <= left for e in splits.get(j, [])):
                rows.append((j, *t))
    return pd.DataFrame(rows, columns=["stock", *COLUMNS])


def sources(m, table):
    """Trades of every signal source."""
    bars = list(research.bars_by_stock(m, table))
    splits = improve.demergers(m, max(CACHE.glob(f"*-{END}")))
    out = {name: setup_trades(m, table, bars, splits, name) for name in research.STRATEGIES}
    out[ALL_SETUPS] = (
        pd.concat(out.values()).sort_values(["entry", "stock"], kind="stable")
        .drop_duplicates(["stock", "entry"]).reset_index(drop=True)
    )
    stocks = candles.prepare(m, table)
    names = [n for n in stocks[0]["signals"] if n != candles.CONTROL]
    for s in stocks:
        s["signals"][ANY_PATTERN] = np.logical_or.reduce([s["signals"][n] for n in names])
        s["floors"][ANY_PATTERN] = s["floors"][names[0]]
    for name in [*names, ANY_PATTERN]:
        out[name] = candles.pattern_trades(m, stocks, name, "any", "any", "hold 10")
    return out


def month_numbers(days):
    n = np.asarray(days.year * 12 + days.month)
    return n - n[0]


def rankings(trades, month_of_day, members, lookback, by):
    """rank[month, stock] (0 is best) from trades closed in the `lookback` months before `month`.

    Stocks need MIN_TRADES closed trades with a positive average return. `members[month]`
    is the universe known at the previous month's last session.
    """
    n_months, n_stocks = members.shape
    t = trades[trades.exit >= 0]
    r = net_return(t.entry_price.to_numpy(), t.exit_price.to_numpy(), COST)
    at = (month_of_day[t.exit.to_numpy()], t.stock.to_numpy())
    count, wins, total = (np.zeros((n_months + 1, n_stocks)) for _ in range(3))
    for grid, value in ((count, 1), (wins, r > 0), (total, r)):
        np.add.at(grid, (at[0] + 1, at[1]), value)
        np.cumsum(grid, axis=0, out=grid)
    rank = np.full((n_months, n_stocks), n_stocks)
    for month in range(1, n_months):
        since = max(month - lookback, 0)
        c = count[month] - count[since]
        s = total[month] - total[since]
        picks = np.flatnonzero((c >= MIN_TRADES) & (s > 1e-12) & members[month])
        win = (wins[month] - wins[since])[picks] / c[picks]
        avg = s[picks] / c[picks]
        keys = (-avg, -win) if by == "win_rate" else (-win, -avg)
        rank[month, picks[np.lexsort(keys)]] = np.arange(len(picks))
    return rank


def measure(m, t, start, end, slots, priority):
    """One year, starting in cash. Signal figures count every trade, portfolio ones only those taken."""
    t = t[(t.entry >= start) & (t.entry < end)].reset_index(drop=True)
    equity, taken = portfolio(t, m.mark, start, end, slots=slots, cost=COST, priority=priority)
    s = pd.Series(equity)
    row = {}
    for prefix, g in (("signal", t), ("portfolio", t.loc[taken])):
        g = g[g.exit >= 0]
        r = net_return(g.entry_price.to_numpy(), g.exit_price.to_numpy(), COST)
        row |= {
            f"{prefix}_trades": len(r),
            f"{prefix}_win_rate": (r > 0).mean() if len(r) else np.nan,
            f"{prefix}_avg_return": r.mean() if len(r) else np.nan,
        }
        if prefix == "portfolio":
            row["avg_hold_sessions"] = float((g.exit - g.entry).mean())
    return row | {
        "return": s.iloc[-1] - 1,
        "max_drawdown": 1 - (s / s.cummax().clip(lower=1)).min(),
    }


def main():
    OUT.mkdir(exist_ok=True)
    m, members = research.load(max(CACHE.glob(f"*-{END}")))
    table = improve.liquid_table(m, members)
    month_of_day = month_numbers(m.days)
    firsts = np.unique(month_of_day, return_index=True)[1]
    known = table[np.maximum(firsts - 1, 0)]
    priority = np.nan_to_num(m.turnover)
    years = {y: tuple(int(m.days.searchsorted(pd.Timestamp(f"{v}-01-01"))) for v in (y, y + 1)) for y in YEARS}
    grid, base, current = [], [], []
    for source, trades in sources(m, table).items():
        month = month_of_day[trades.entry.to_numpy()]
        for year, (start, end) in years.items():
            for n in NS:
                base.append({"source": source, "n": n, "year": year}
                            | measure(m, trades, start, end, n, priority))
        for by in RANKS:
            for lookback in MS:
                rank = rankings(trades, month_of_day, known, lookback, by)
                position = rank[month, trades.stock.to_numpy()]
                for n in NS:
                    chosen = trades[position < n]
                    picked = (rank < n).sum(1)
                    for year, (start, end) in years.items():
                        inside = np.unique(month_of_day[start:end])
                        grid.append(
                            {"source": source, "ranked_by": by, "m": lookback, "n": n, "year": year,
                             "avg_stocks_picked": picked[inside].mean()}
                            | measure(m, chosen, start, end, n, priority)
                        )
                if source in (ALL_SETUPS, ANY_PATTERN):
                    last = len(rank) - 1
                    for stock in np.argsort(rank[last], kind="stable")[: max(NS)]:
                        if rank[last, stock] < max(NS):
                            current.append({
                                "source": source, "ranked_by": by, "m": lookback,
                                "rank": rank[last, stock] + 1,
                                "symbol": m.symbols.iat[len(m.days) - 1, stock],
                            })
        print(source, flush=True)
    pd.DataFrame(grid).to_csv(OUT / "grid.csv", index=False)
    pd.DataFrame(base).to_csv(OUT / "no_selection.csv", index=False)
    pd.DataFrame(current).to_csv(OUT / "picks_current_month.csv", index=False)


if __name__ == "__main__":
    main()
