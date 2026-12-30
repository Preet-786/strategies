"""Every pattern, with and without volume and trend, then top-n stocks by past success."""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from ...common import improve
from ...common import run as research
from ...common.backtest import COLUMNS, portfolio, rank_stocks, trade_stats
from ...common.indicators import uptrend
from .engine import EXITS, trades
from .patterns import detect

OUT = Path(__file__).with_name("results")
VOLUME = {"any": (0, np.inf), "high": (1.5, np.inf), "low": (0, 1.0)}
TRENDS = ("any", "uptrend")
CONTROL = "random day"
PERIODS = improve.PERIODS
COST = research.COST


def prepare(m, table):
    """Per-stock arrays and signals, computed once."""
    splits = improve.demergers(m, max(CACHE.glob(f"*-{END}")))
    first = m.days.searchsorted(pd.Timestamp("2021-10-01"))
    stocks = []
    for j, day, b in research.bars_by_stock(m, table):
        ok = (day >= first) & table[day, j] & (m.raw_close[day, j] > research.MIN_PRICE)
        for e in splits.get(j, []):
            ok &= ~((day >= e) & (day <= e + 20))
        found = detect(b)
        found[CONTROL] = (np.ones(len(day), bool), 1)
        floors = {n: b.low.rolling(n).min().to_numpy() for n in (1, 2, 3)}
        stocks.append(
            {
                "j": j, "day": day,
                "arrays": [b[c].to_numpy() for c in ("open", "high", "low", "close")],
                "rvol": (b.volume / b.volume.shift().rolling(20).mean()).to_numpy(),
                "uptrend": uptrend(b).to_numpy(),
                "signals": {name: s & ok for name, (s, _) in found.items()},
                "floors": {name: floors[n] for name, (_, n) in found.items()},
                "splits": splits.get(j, []),
            }
        )
    return stocks


def pattern_trades(m, stocks, name, volume, trend, exit_):
    rows = []
    low, high = VOLUME[volume]
    for s in stocks:
        signal = s["signals"][name]
        if volume != "any":
            signal = signal & (s["rvol"] > low) & (s["rvol"] < high)
        if trend == "uptrend":
            signal = signal & s["uptrend"]
        for t in trades(s["day"], *s["arrays"], signal, s["floors"][name], **EXITS[exit_]):
            left = t[1] if t[1] >= 0 else len(m.days) - 1
            if not any(t[0] < e <= left for e in s["splits"]):
                rows.append((s["j"], *t))
    return pd.DataFrame(rows, columns=["stock", *COLUMNS])


def between(m, t, period):
    start, end = (int(m.days.searchsorted(pd.Timestamp(d))) for d in PERIODS[period])
    return t[(t.entry >= start) & (t.entry < end)]


def all_patterns(m, stocks, names):
    rows, priority = [], np.nan_to_num(m.turnover)
    for name in [*names, CONTROL]:
        for volume in VOLUME:
            if name == CONTROL and volume != "any":
                continue
            for trend in TRENDS:
                for exit_ in EXITS:
                    t = pattern_trades(m, stocks, name, volume, trend, exit_)
                    for period in PERIODS:
                        if (between(m, t, period).exit >= 0).sum():
                            rows.append(
                                {"pattern": name, "volume": volume, "trend": trend,
                                 "exit": exit_, "period": period}
                                | improve.evaluate(m, t, period, priority)
                            )
        print(name, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "patterns.csv", index=False)


def top_n(m, table, stocks, names):
    """Rank stocks on the same pattern's trades in the previous months, then trade it."""
    start, priority = int(m.days.searchsorted(research.START)), np.nan_to_num(m.turnover)
    rows = []
    for name in names:
        for volume in ("any", "high"):
            for exit_ in EXITS:
                t = pattern_trades(m, stocks, name, volume, "any", exit_)
                for lookback in (6, 12, 24):
                    for months in (3, 6):
                        resets = research.reselections(m, months)
                        ends = [*resets[1:], len(m.days)]
                        for by in ("win_rate", "return"):
                            for n in (5, 10, 20):
                                parts = []
                                for a, b in zip(resets, ends):
                                    cutoff = a - 1
                                    since = m.days.searchsorted(m.days[cutoff] - pd.DateOffset(months=lookback))
                                    picks = rank_stocks(
                                        t, m.mark, since, cutoff, table[cutoff],
                                        by=by, n=n, min_trades=2, cost=COST,
                                    )
                                    parts.append(t[(t.entry >= a) & (t.entry < b) & t.stock.isin(picks)])
                                chosen = pd.concat(parts).reset_index(drop=True)
                                equity, taken = portfolio(
                                    chosen, m.mark, start, len(m.days),
                                    slots=n, cost=COST, priority=priority,
                                )
                                held = chosen.loc[taken]
                                if not (held.exit >= 0).sum():
                                    continue
                                rows.append(
                                    {"pattern": name, "volume": volume, "exit": exit_,
                                     "lookback": lookback, "reselect_months": months,
                                     "ranked_by": by, "n": n}
                                    | trade_stats(held, COST)
                                    | research.curve_stats(m, equity, start)
                                )
        print("top-n", name, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "top_n.csv", index=False)


def load():
    m, members = research.load(max(CACHE.glob(f"*-{END}")))
    table = improve.liquid_table(m, members)
    stocks = prepare(m, table)
    return m, table, stocks, [n for n in stocks[0]["signals"] if n != CONTROL]


def main():
    OUT.mkdir(exist_ok=True)
    m, table, stocks, names = load()
    all_patterns(m, stocks, names)
    top_n(m, table, stocks, names)


if __name__ == "__main__":
    main()
