"""Simple filters and exits for the reversion setups, chosen on 2024-25 and checked elsewhere."""

import numpy as np
import pandas as pd

from utils.backtesting.membership import END
from utils.market_data import CACHE

from . import run as research
from .backtest import COLUMNS, net_return, portfolio, stock_trades

STRATEGIES = [
    "bollinger_reversion",
    "double_seven",
    "rsi2_reversion",
    "cumulative_rsi",
    "down_streak",
]
FILTERS = {
    "none": (),
    "volume": ("volume",),
    "market200": ("market200",),
    "market50": ("market50",),
    "volume+market200": ("volume", "market200"),
    "volume+market50": ("volume", "market50"),
}
EXITS = {"original": {}, "10% stop": {"stop": 0.10}, "max 10 sessions": {"max_hold": 10}}
PERIODS = {
    "2022-23": ("2022-07-01", "2024-01-01"),
    "2024": ("2024-01-01", "2025-01-01"),
    "2025": ("2025-01-01", "2026-01-01"),
    "2026": ("2026-01-01", "2027-01-01"),
    "2024-26": ("2024-01-01", "2027-01-01"),
}
COST, SLOTS, CAPITAL = research.COST, 10, 1_000_000


def liquid_table(m, members, size=750):
    """Before the membership archive: the most traded names, re-picked each month."""
    table = members.copy()
    first = m.days.searchsorted(research.START)
    month = None
    for i in range(1, first):
        if m.days[i].month != month:
            month = m.days[i].month
            turnover = np.nan_to_num(m.turnover[i - 1])
            names = np.zeros(len(m.ids), bool)
            names[np.argsort(-turnover)[:size]] = True
            names &= turnover > 0
        table[i] = names
    return table


def demergers(m, snapshot):
    events = pd.read_parquet(snapshot / "actions.parquet")
    events = events[events.purpose.str.contains("emerger", case=False, na=False)]
    dates = (
        pd.to_datetime(events.exDate, utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .dt.normalize()
    )
    out = {}
    for stock, date in zip(events.stockId, dates):
        if stock in m.ids and date <= m.days[-1]:
            out.setdefault(m.ids.get_loc(stock), []).append(int(m.days.searchsorted(date)))
    return out


def market_filters(m):
    index = m.indices["NIFTY 500"].dropna()
    return {
        f"market{n}": (index > index.rolling(n).mean()).reindex(m.days).ffill().fillna(False).to_numpy(bool)
        for n in (200, 50)
    }


def build(m, table, bars, module, splits, markets):
    """Trades for every filter and exit combination of one strategy."""
    rows = {(f, e): [] for f in FILTERS for e in EXITS}
    first = m.days.searchsorted(research.HISTORY)
    for j, day, b in bars:
        entry, exit_ = module.signals(b)
        ok = entry.to_numpy() & (day >= first) & table[day, j] & (m.raw_close[day, j] > research.MIN_PRICE)
        # A demerger leaves a false price drop behind.
        for e in splits.get(j, []):
            ok &= ~((day >= e) & (day <= e + 20))
        rvol = (b.volume / b.volume.shift().rolling(20).mean()).to_numpy()
        passed = {"volume": rvol > 1.5} | {k: v[day] for k, v in markets.items()}
        arrays = [b[c].to_numpy() for c in ("open", "high", "low", "close")]
        for filter_, needs in FILTERS.items():
            signal = ok.copy()
            for need in needs:
                signal &= passed[need]
            for exit_name, extra in EXITS.items():
                for t in stock_trades(day, *arrays, signal, exit_.to_numpy(), **(module.OPTIONS | extra)):
                    entered, left = t[0], t[1] if t[1] >= 0 else len(m.days) - 1
                    if not any(entered < e <= left for e in splits.get(j, [])):
                        rows[filter_, exit_name].append((j, *t))
    return {k: pd.DataFrame(v, columns=["stock", *COLUMNS]) for k, v in rows.items()}


def evaluate(m, trades, period, priority, slots=SLOTS, idle_rate=0.0):
    begin, until = PERIODS[period]
    start, end = int(m.days.searchsorted(pd.Timestamp(begin))), int(m.days.searchsorted(pd.Timestamp(until)))
    t = trades[(trades.entry >= start) & (trades.entry < end)].reset_index(drop=True)
    equity, taken = portfolio(t, m.mark, start, end, slots=slots, cost=COST, priority=priority)
    closed = t[t.exit >= 0]
    r = pd.Series(net_return(closed.entry_price.to_numpy(), closed.exit_price.to_numpy(), COST))
    win = r > 0
    held = t.loc[taken]
    occupied = np.zeros(end - start)
    for a, b in zip(held.entry, held.exit):
        occupied[a - start : (b if b >= 0 else end) - start + 0] += 1
    exposure = occupied.mean() / slots
    s = pd.Series(equity, index=m.days[start:end])
    daily = s / s.shift(fill_value=1.0) - 1
    if idle_rate:
        daily += np.clip(1 - occupied / slots, 0, 1) * idle_rate / 252
        s = (1 + daily).cumprod()
    years = (s.index[-1] - s.index[0]).days / 365.25
    taken_closed = held[held.exit >= 0]
    taken_r = pd.Series(net_return(taken_closed.entry_price.to_numpy(), taken_closed.exit_price.to_numpy(), COST))
    return {
        "signals": len(r),
        "win_rate": win.mean(),
        "avg_return_per_trade": r.mean(),
        "median_return_per_trade": r.median(),
        "avg_win": r[win].mean(),
        "avg_loss": r[~win].mean(),
        "profit_factor": r[win].sum() / -r[~win].sum() if (~win).any() else np.nan,
        "avg_sessions_held": float((closed.exit - closed.entry).mean()),
        "portfolio_trades": len(taken_r),
        "portfolio_win_rate": (taken_r > 0).mean(),
        "portfolio_avg_return_per_trade": taken_r.mean(),
        "total_return": s.iloc[-1] - 1,
        "cagr": s.iloc[-1] ** (1 / years) - 1,
        "max_drawdown": 1 - (s / s.cummax().clip(lower=1)).min(),
        "sharpe": daily.mean() / daily.std() * np.sqrt(252) if daily.std() else np.nan,
        "exposure": exposure,
        "final_of_10_lakh": s.iloc[-1] * CAPITAL,
    }


def main():
    snapshot = max(CACHE.glob(f"*-{END}"))
    m, members = research.load(snapshot)
    table = liquid_table(m, members)
    bars = list(research.bars_by_stock(m, table))
    splits, markets = demergers(m, snapshot), market_filters(m)
    priority = np.nan_to_num(m.turnover)
    rows, built = [], {}
    for name in STRATEGIES:
        module = research.strategy_module(name)
        built[name] = build(m, table, bars, module, splits, markets)
        for (filter_, exit_name), trades in built[name].items():
            for period in PERIODS:
                rows.append(
                    {"strategy": name, "filter": filter_, "exit": exit_name, "period": period}
                    | evaluate(m, trades, period, priority)
                )
        print(name, flush=True)
    out = research.ROOT / "common" / "results"
    out.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "improvements.csv", index=False)
    index = m.indices["NIFTY 500"].reindex(m.days).ffill()
    bench = []
    for period, (begin, until) in PERIODS.items():
        x = index[(index.index >= begin) & (index.index < until)]
        before = index[index.index < begin].iloc[-1]
        bench.append({"period": period, "total_return": x.iloc[-1] / before - 1,
                      "max_drawdown": 1 - (x / x.cummax().clip(lower=before)).min()})
    pd.DataFrame(bench).to_csv(out / "nifty500.csv", index=False)


if __name__ == "__main__":
    main()
