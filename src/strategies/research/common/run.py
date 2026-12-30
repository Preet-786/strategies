"""Run every strategy: all signals, volume variants, controls and top-n baskets."""

import argparse
import importlib
from pathlib import Path

import numpy as np
import pandas as pd

from utils.backtesting.config import Settings
from utils.backtesting.market import Market
from utils.backtesting.membership import END, UNION, memberships
from utils.market_data import CACHE

from .backtest import COLUMNS, portfolio, rank_stocks, stock_trades, trade_stats

ROOT = Path(__file__).resolve().parents[1]
STRATEGIES = [
    "rsi2_reversion",
    "cumulative_rsi",
    "ibs_reversion",
    "double_seven",
    "bollinger_reversion",
    "down_streak",
    "momentum_dip",
    "breakout_target",
]
VOLUME = {"none": None, "high": (1.5, np.inf), "low": (0, 1.0)}
START = pd.Timestamp("2024-01-01")
HISTORY = pd.Timestamp("2022-06-01")
COST, MIN_PRICE, LOOKBACK, SLOTS = 0.002, 20, 12, 20
MOMENTUM = ("momentum_dip", "breakout_target")


def group(name):
    return "momentum" if name in MOMENTUM else "swing"


def folder(name):
    return ROOT / group(name) / name


def strategy_module(name):
    return importlib.import_module(f"strategies.research.{group(name)}.{name}.strategy")


def load(snapshot):
    members = memberships(snapshot, ROOT / "common" / "membership")
    cfg = Settings(universe=UNION, membership=str(members), end=END)
    m = Market.load(snapshot, cfg)
    changes = sorted(m.membership[m.membership.universe == UNION].date.unique())
    table = np.zeros((len(m.days), len(m.ids)), bool)
    for date in changes:
        i = m.days.searchsorted(date)
        table[i:] = m.members(cfg, date)
    # Sessions before the archive only feed the first ranking: use its first snapshot.
    table[: m.days.searchsorted(changes[0])] = m.members(cfg, changes[0])
    return m, table


def bars_by_stock(m, table):
    for j in np.flatnonzero(table.any(0)):
        day = np.flatnonzero(m.traded[:, j])
        if len(day) > 200:
            yield j, day, pd.DataFrame(
                {
                    "open": m.open[day, j],
                    "high": m.high[day, j],
                    "low": m.low[day, j],
                    "close": m.close[day, j],
                    "volume": m.volume[day, j],
                }
            )


def all_trades(m, table, bars, module):
    """Every trade per volume variant, plus the any-uptrend-day control."""
    rows = {name: [] for name in [*VOLUME, "control"]}
    first = m.days.searchsorted(HISTORY)
    for j, day, b in bars:
        entry, exit_ = module.signals(b)
        rvol = (b.volume / b.volume.shift().rolling(20).mean()).to_numpy()
        ok = (
            (day >= first)
            & table[day, j]
            & (m.raw_close[day, j] > MIN_PRICE)
        )
        arrays = [b[c].to_numpy() for c in ("open", "high", "low", "close")]
        variants = {"control": module.control(b).to_numpy() & ok}
        for name, band in VOLUME.items():
            signal = entry.to_numpy() & ok
            if band:
                signal = signal & (rvol > band[0]) & (rvol < band[1])
            variants[name] = signal
        for name, signal in variants.items():
            for trade in stock_trades(day, *arrays, signal, exit_.to_numpy(), **module.OPTIONS):
                rows[name].append((j, *trade))
    return {
        name: pd.DataFrame(r, columns=["stock", *COLUMNS]) for name, r in rows.items()
    }


def reselections(m, months):
    dates = pd.date_range(START, m.days[-1], freq=pd.DateOffset(months=months))
    return [int(m.days.searchsorted(d)) for d in dates]


def basket_trades(m, table, trades, *, by, n, months):
    """Entries allowed only for the stocks ranked at the session before each reset."""
    starts = reselections(m, months)
    parts = []
    for a, b in zip(starts, [*starts[1:], len(m.days)]):
        cutoff = a - 1
        first = m.days.searchsorted(m.days[cutoff] - pd.DateOffset(months=LOOKBACK))
        picks = rank_stocks(
            trades, m.mark, first, cutoff, table[cutoff],
            by=by, n=n, min_trades=3, cost=COST,
        )
        parts.append(
            trades[(trades.entry >= a) & (trades.entry < b) & trades.stock.isin(picks)]
        )
    return pd.concat(parts)


def curve_stats(m, equity, start):
    s = pd.Series(equity, index=m.days[start:])
    years = (s.index[-1] - s.index[0]).days / 365.25
    yearly = s.groupby(s.index.year).last()
    yearly = yearly / yearly.shift(fill_value=1.0) - 1
    return {
        "cagr": s.iloc[-1] ** (1 / years) - 1,
        "max_drawdown": 1 - (s / s.cummax().clip(lower=1)).min(),
        **{f"return_{y}": v for y, v in yearly.items()},
    }


def study(m, table, bars, name):
    module = strategy_module(name)
    trades = all_trades(m, table, bars, module)
    start = int(m.days.searchsorted(START))
    priority = np.nan_to_num(m.turnover)
    signals, baskets, yearly = [], [], []
    for volume, t in trades.items():
        live = t[t.entry >= start]
        signals.append(
            {"volume": volume}
            | trade_stats(live, COST)
            | {"win_rate_before_cost": trade_stats(live, 0)["win_rate"],
               "avg_trade_before_cost": trade_stats(live, 0)["avg_trade"]}
        )
        for year, g in live.groupby(m.days[live.entry].year):
            yearly.append({"volume": volume, "year": year} | trade_stats(g, COST))
    for volume in VOLUME:
        t = trades[volume]
        runs = [("all signals", "-", SLOTS, 0, t)]
        runs += [
            ("top n", by, n, months, basket_trades(m, table, t, by=by, n=n, months=months))
            for by in ("win_rate", "return")
            for n in (5, 10, 20)
            for months in (3, 6)
        ]
        for mode, by, n, months, chosen in runs:
            chosen = chosen.reset_index(drop=True)
            equity, taken = portfolio(
                chosen, m.mark, start, len(m.days), slots=n, cost=COST, priority=priority
            )
            baskets.append(
                {"volume": volume, "selection": mode, "ranked_by": by, "n": n,
                 "reselect_months": months}
                | trade_stats(chosen.loc[taken], COST)
                | curve_stats(m, equity, start)
            )
    out = folder(name) / "results"
    out.mkdir(exist_ok=True)
    pd.DataFrame(signals).to_csv(out / "signals.csv", index=False)
    pd.DataFrame(yearly).to_csv(out / "by_year.csv", index=False)
    pd.DataFrame(baskets).to_csv(out / "portfolios.csv", index=False)
    t = trades["none"]
    t = t[t.entry >= start]
    pd.DataFrame(
        {
            "symbol": [m.symbols.iat[r.entry, r.stock] for r in t.itertuples()],
            "entry_date": m.days[t.entry],
            "exit_date": [m.days[x] if x >= 0 else pd.NaT for x in t.exit],
            "entry_price": t.entry_price,
            "exit_price": t.exit_price,
            "reason": t.reason,
        }
    ).to_csv(out / "trades.csv", index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=max(CACHE.glob(f"*-{END}")))
    parser.add_argument("strategies", nargs="*", default=STRATEGIES)
    args = parser.parse_args()
    m, table = load(args.snapshot)
    bars = list(bars_by_stock(m, table))
    for name in args.strategies:
        study(m, table, bars, name)
        print(name, flush=True)


if __name__ == "__main__":
    main()
