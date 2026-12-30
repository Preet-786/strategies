"""After n profitable trades of a pattern on a stock, how does the next one do?"""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from ...common import improve
from ...common import run as research
from ...common.backtest import net_return
from .engine import EXITS
from .study import CONTROL, COST, OUT, between, pattern_trades, prepare

STREAKS = (1, 2, 3, 4, 5)


def with_history(t):
    """Count each stock's unbroken run of winners and losers before every trade."""
    t = t.sort_values(["stock", "entry"]).reset_index(drop=True)
    r = net_return(t.entry_price, t.exit_price, COST)
    for name, hit in (("wins_before", r > 0), ("losses_before", r <= 0)):
        run = hit.astype(int).groupby([t.stock, (~hit).groupby(t.stock).cumsum()]).cumsum()
        t[name] = run.groupby(t.stock).shift(fill_value=0)
    t["r"] = r.where(t.exit >= 0)
    return t


def interval(values, months, draws=2000):
    """95% range for a mean, resampling whole months because trades share market moves."""
    groups = pd.Series(values).groupby(months).agg(["sum", "size"]).to_numpy()
    if len(groups) < 2:
        return np.nan, np.nan
    picks = np.random.default_rng(42).integers(0, len(groups), (draws, len(groups)))
    total = groups[picks].sum(axis=1)
    return tuple(np.quantile(total[:, 0] / total[:, 1], [0.025, 0.975]))


def main():
    m, members = research.load(max(CACHE.glob(f"*-{END}")))
    table = improve.liquid_table(m, members)
    # Earlier trades of a stock count even from before it joined the index.
    ever = np.tile(table.any(0), (len(m.days), 1))
    stocks = prepare(m, ever)
    names = [n for n in stocks[0]["signals"] if n != CONTROL]
    priority = np.nan_to_num(m.turnover)
    month = m.days.to_period("M")
    rows, portfolios, current = [], [], []
    for exit_ in EXITS:
        everything = []
        for name in [*names, CONTROL]:
            t = with_history(pattern_trades(m, stocks, name, "any", "any", exit_))
            # Only signals on stocks that were in the universe at the time.
            t = t[table[np.maximum(t.entry - 1, 0), t.stock]]
            t["month"] = month[t.entry].astype(str)
            t["excess"] = t.r - t.groupby("month").r.transform("mean")
            everything.append(t.assign(pattern=name))
        everything = pd.concat(everything, ignore_index=True)
        pooled = everything[everything.pattern != CONTROL]
        groups = [("all patterns", pooled), (CONTROL, everything[everything.pattern == CONTROL])]
        groups += [(n, everything[everything.pattern == n]) for n in names]
        for name, t in groups:
            for period in ("2022-23", "2024", "2025", "2026", "2024-26"):
                g = between(m, t, period)
                g = g[g.exit >= 0]
                picks = [("all signals", 0, g)]
                picks += [("after wins", n, g[g.wins_before >= n]) for n in STREAKS]
                picks += [("after losses", n, g[g.losses_before >= n]) for n in STREAKS]
                for condition, n, x in picks:
                    if not len(x):
                        continue
                    low, high = interval(x.excess.to_numpy(), x.month.to_numpy()) if period == "2024-26" else (np.nan, np.nan)
                    rows.append(
                        {"exit": exit_, "pattern": name, "period": period, "condition": condition, "n": n,
                         "trades": len(x), "win_rate": (x.r > 0).mean(), "avg_return": x.r.mean(),
                         "median_return": x.r.median(), "vs_same_month": x.excess.mean(),
                         "vs_same_month_low": low, "vs_same_month_high": high}
                    )
        for n in (0, *STREAKS):
            chosen = pooled[pooled.wins_before >= n].drop_duplicates(["stock", "entry"])
            for period in ("2022-23", "2024", "2025", "2026", "2024-26"):
                portfolios.append(
                    {"exit": exit_, "wins_before": n, "period": period}
                    | improve.evaluate(m, chosen, period, priority)
                )
        print(exit_, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "streaks.csv", index=False)
    pd.DataFrame(portfolios).to_csv(OUT / "streak_portfolios.csv", index=False)

    # Today's signals on stocks whose last trades of that pattern all won (hold 10).
    last = len(m.days) - 1
    for name in names:
        t = with_history(pattern_trades(m, stocks, name, "any", "any", "hold 10"))
        done = t[t.exit >= 0]
        for s in stocks:
            j = s["j"]
            if not table[last, j]:
                continue
            for i in np.flatnonzero(s["signals"][name] & (s["day"] > last - 5)):
                signal = s["day"][i]
                past = done[(done.stock == j) & (done.exit <= signal)].r.to_numpy()
                run = int(np.argmax(past[::-1] <= 0)) if (past <= 0).any() else len(past)
                if run >= 3:
                    current.append(
                        {"symbol": m.symbols.iat[last, j], "pattern": name, "signal_date": m.days[signal].date(),
                         "close": m.raw_close[signal, j], "stop": s["floors"][name][i] / m.scale[signal, j],
                         "wins_in_a_row": run, "past_trades": len(past),
                         "avg_of_streak": past[-run:].mean(),
                         "return_since_entry": s["arrays"][3][-1] / s["arrays"][0][i + 1] - 1 if i + 1 < len(s["day"]) else np.nan}
                    )
    pd.DataFrame(current).sort_values(["wins_in_a_row", "past_trades"], ascending=False).to_csv(
        OUT / "streak_forming_now.csv", index=False
    )


if __name__ == "__main__":
    main()
