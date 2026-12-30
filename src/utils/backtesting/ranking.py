"""Independent stock sleeves for historical scoring and reference portfolios."""

import numpy as np
import pandas as pd


def monday(date):
    return date + pd.Timedelta(days=(-date.weekday()) % 7)


def schedule(m, cfg):
    start = pd.Timestamp(cfg.start)
    anchor = start
    out = {}
    n = 0
    while anchor <= m.days[-1]:
        first = monday(anchor)
        i = m.days.searchsorted(first)
        if i < len(m.days):
            out[i] = first - pd.Timedelta(days=1)
        n += 1
        anchor = start + pd.DateOffset(months=n * cfg.rebalance_months)
    if not out:
        raise ValueError("No executable full week in evaluation interval")
    return out


def divide(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.divide(a, b)


def sleeves(m, cfg, start, end, hold=False, liquidate=True):
    """Evaluate many independent equal-funded fractional strategies simultaneously."""
    size = len(m.ids)
    cash = np.ones(size)
    qty = np.zeros(size)
    basis = np.ones(size)
    wins = np.zeros(size)
    count = np.zeros(size)
    gains = np.zeros(size)
    losses = np.zeros(size)
    best = np.zeros(size)
    exposed = np.zeros(size)
    nav = np.empty((end - start, size))
    entry = m.w["entry"].to_numpy()
    exit_ = m.w["exit"].to_numpy()
    pending = np.zeros(size, bool)
    buy = np.zeros(size, bool)
    unit = cfg.capital / cfg.top_n

    def sell(mask, price, cost, fixed, record):
        if not mask.any():
            return
        proceeds = np.maximum(0, qty[mask] * price[mask] * (1 - cost) - fixed / unit)
        cash[mask] += proceeds
        qty[mask] = 0
        if record:
            r = cash[mask] / basis[mask] - 1
            count[mask] += 1
            wins[mask] += r > 0
            gains[mask] += np.maximum(r, 0)
            losses[mask] += np.maximum(-r, 0)
            best[mask] = np.maximum(best[mask], r)

    for i in range(start, end):
        b, s, dp = cfg.fees(m.days[i])
        for j, value in m.cashflows.get(i, {}).items():
            cash[j] += qty[j] * value
        for j, value in m.terminal.get(i, {}).items():
            mask = (np.arange(size) == j) & (qty > 0)
            sell(mask, np.full(size, value), 0, 0, True)
        if m.new_week[i]:
            k = m.wi[i] - 1
            if k < 0:
                raise ValueError("No warm-up history")
            if hold:
                buy = np.full(size, i == start)
            else:
                pending |= exit_[k] & (qty > 0)
                buy = entry[k] & (qty == 0)
        active = m.traded[i]
        sell_now = pending & active
        sell(sell_now, m.open[i], s, dp, True)
        pending[sell_now] = False
        fill = buy & active & (qty == 0) & ~sell_now
        if cfg.price_filter == "point_in_time":
            fill &= m.raw_open[i] > cfg.min_price
        basis[fill] = cash[fill]
        qty[fill] = cash[fill] / (m.open[i, fill] * (1 + b))
        cash[fill] = 0
        buy[active] = False
        exposed += qty > 0
        nav[i - start] = cash + qty * np.nan_to_num(m.mark[i])
    if not liquidate:
        return nav
    forced = qty > 0
    organic = count.copy()
    sell(forced, m.mark[end - 1], s, dp, cfg.include_forced)
    nav[-1] = cash
    years = (m.days[end - 1] - m.days[start]).days / 365.25 + 1 / 365.25
    growth = nav[-1] ** (1 / years) - 1
    full = np.vstack([np.ones(size), nav])
    dd = 1 - (full / np.maximum.accumulate(full, axis=0)).min(axis=0)
    r = divide(np.diff(full, axis=0), full[:-1])
    w = divide(wins, count)
    z = 1.96
    n = np.maximum(count, 1)
    wilson = (
        w + z * z / (2 * n) - z * np.sqrt((w * (1 - w) + z * z / (4 * n)) / n)
    ) / (1 + z * z / n)
    return pd.DataFrame(
        {
            "net": cash - 1,
            "cagr": growth,
            "drawdown": dd,
            "win_rate": w,
            "trades": count,
            "organic": organic,
            "forced": forced.astype(int),
            "profit_factor": divide(gains, losses),
            "avg_win": divide(gains, wins),
            "avg_loss": -divide(losses, count - wins),
            "exposure": exposed / len(nav),
            "ex_best": cash / (1 + best) - 1,
            "sharpe": divide(r.mean(0), r.std(0)) * np.sqrt(252),
            "sortino": divide(r.mean(0), np.square(np.minimum(r, 0)).mean(0) ** 0.5)
            * np.sqrt(252),
            "calmar": divide(growth, dd),
            "wilson": wilson,
            "bayesian": (wins + 1) / (count + 2),
            "consistency": (r > 0).mean(0),
        },
        index=m.ids,
    )


def relative(m, i, months):
    j = m.days.searchsorted(m.days[i] - pd.DateOffset(months=months), side="right") - 1
    if "NIFTY 500" not in m.indices or j < 0:
        return np.full(len(m.ids), np.nan)
    idx = m.indices["NIFTY 500"].reindex([m.days[j], m.days[i]])
    return m.mark[i] / m.mark[j] / (idx.iloc[1] / idx.iloc[0]) - 1


def ranking(m, cfg, cutoff):
    until = m.days.searchsorted(cutoff, side="right")
    first = monday(
        cutoff + pd.Timedelta(days=1) - pd.DateOffset(months=cfg.lookback_months)
    )
    start = m.days.searchsorted(first)
    if until <= start or not start or m.wi[start] < 50:
        raise ValueError(
            f"{cutoff.date()}: need 50 completed weeks before {first.date()} and full {cfg.lookback_months}-month window"
        )
    i = until - 1
    # Weekend index-only sessions have no cross-section to screen. Stay within the signal week.
    while i > 0 and not m.traded[i].any() and m.wi[i - 1] == m.wi[i]:
        i -= 1
    f = sleeves(m, cfg, start, until)
    f["symbol"] = m.symbols.iloc[i]
    f["cutoff"] = cutoff
    f["quote_date"] = m.days[i]
    f["rank_start"] = m.days[start]
    f["coverage"] = m.traded[start:until].mean(0)
    f["liquidity"] = m.turnover[i]
    f["momentum"] = m.close[i] / m.mark[start - 1] - 1
    f["rs"] = relative(m, i, cfg.rs_months)
    f["j"] = np.arange(len(m.ids))
    f["weeks"] = m.history[m.wi[start] - 1]
    f["sector"] = m.labels(cutoff).sector
    p = -1 if cfg.price_filter == "latest" else i
    f["price_date"] = m.days[p]
    f["price"] = m.raw_close[p]
    f["reason"] = ""

    def reject(mask, why):
        f.loc[(f.reason == "") & mask, "reason"] = why

    reject(f.price.isna(), "missing price")
    reject(~(f.price > cfg.min_price), "price floor")
    reject(~m.members(cfg, cutoff), "nonmember")
    reject(~m.traded[i], "no cutoff bar")
    reject(~np.isin(m.series[i], cfg.series), "series")
    if cfg.symbols:
        reject(~f.symbol.isin(cfg.symbols), "symbol")
    if cfg.exclude_regex:
        reject(f.symbol.str.contains(cfg.exclude_regex, na=False), "instrument")
    reject(f.weeks < 50, "warmup")
    reject(f.coverage < cfg.min_coverage, "coverage")
    if cfg.min_turnover:
        reject(~(f.liquidity >= cfg.min_turnover), "liquidity")
    reject(f.trades < cfg.min_trades, "trade count")
    if cfg.min_win_rate:
        reject(~(f.win_rate >= cfg.min_win_rate), "win rate")
    if cfg.sector_limit or cfg.sector_cap:
        reject(f.sector == "Unknown", "unknown sector")
    if cfg.rs_filter:
        if cfg.rs_filter == "positive":
            ok = f.rs > 0
        elif cfg.rs_filter == "rising":
            ok = f.rs > relative(m, m.week_start[m.wi[i]] - 1, cfg.rs_months)
        else:
            ok = (
                f.rs.where(f.reason == "").rank(pct=True)
                > 1 - int(cfg.rs_filter[3:]) / 100
            )
        reject(~ok, "relative strength")
    if cfg.rank == "composite":
        # Missing metrics get no credit. Infinite positive ratios rank above finite values.
        ranks = f.loc[f.reason == "", list(cfg.weights)].rank(pct=True).fillna(0)
        f["score"] = ranks.dot(pd.Series(cfg.weights)) / sum(cfg.weights.values())
    else:
        f["score"] = f[cfg.rank]
    reject(f.score.isna(), "undefined score")
    f = f.sort_values(
        ["reason", "score", "net", "j"], ascending=[True, False, False, True]
    )
    f["rank"] = np.where(f.reason == "", np.arange(1, len(f) + 1), np.nan)
    f.index.name = "stockId"
    return f
