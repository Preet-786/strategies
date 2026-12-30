from itertools import groupby, product

import numpy as np
import pandas as pd


def ratio(a, b):
    return a / b if b and np.isfinite(b) else np.nan


def returns(nav, initial):
    r = nav.pct_change(fill_method=None)
    r.iloc[0] = nav.iloc[0] / initial - 1
    return r


def calendar(nav, initial, freq):
    return returns(nav, initial).add(1).groupby(nav.index.to_period(freq)).prod() - 1


def underwater(nav, initial):
    return nav / nav.cummax().clip(lower=initial) - 1


def performance(nav, initial, benchmark=None):
    r = returns(nav, initial)
    dd = underwater(nav, initial)
    days = (nav.index[-1] - nav.index[0]).days + 1
    cagr = (nav.iloc[-1] / initial) ** (365.25 / days) - 1
    depths = dd[dd < 0]
    longest = recovery = 0
    if len(depths):
        periods = (dd == 0).cumsum()
        for _, part in depths.groupby(periods):
            l = nav.index.get_loc(part.index[0])
            h = nav.index.get_loc(part.index[-1]) + 1
            end = nav.index[min(h, len(nav) - 1)]
            longest = max(longest, (end - nav.index[max(0, l - 1)]).days)
            if part.min() == dd.min():
                recovery = (end - part.idxmin()).days if h < len(nav) else np.nan
    result = {
        "initial": initial,
        "final": nav.iloc[-1],
        "pnl": nav.iloc[-1] - initial,
        "total_return": nav.iloc[-1] / initial - 1,
        "cagr": cagr,
        "volatility": r.std() * np.sqrt(252),
        "max_drawdown": -dd.min(),
        "drawdown_days": longest,
        "recovery_days": recovery,
        "sharpe": ratio(r.mean() * np.sqrt(252), r.std()),
        "sortino": ratio(
            r.mean() * np.sqrt(252), np.sqrt((r.clip(upper=0) ** 2).mean())
        ),
        "calmar": ratio(cagr, -dd.min()),
    }
    if benchmark is not None:
        b = returns(benchmark, initial)
        beta = ratio(r.cov(b), b.var())
        result.update(
            beta=beta,
            alpha=(r.mean() - beta * b.mean()) * 252,
            information_ratio=ratio((r - b).mean() * np.sqrt(252), (r - b).std()),
            excess_return=(nav.iloc[-1] - benchmark.iloc[-1]) / initial,
        )
    return result


def trades(t):
    if t.empty:
        return {"trades": 0}
    r = t.trade_return
    win = r > 0
    loss = r < 0

    def streak(mask):
        return max((len(list(g)) for k, g in groupby(mask) if k), default=0)

    return {
        "trades": len(t),
        "wins": win.sum(),
        "losses": loss.sum(),
        "win_rate": win.mean(),
        "avg_win": r[win].mean(),
        "avg_loss": r[loss].mean(),
        "median_trade": r.median(),
        "profit_factor": ratio(t.pnl[win].sum(), -t.pnl[loss].sum()),
        "expectancy": r.mean(),
        "holding_days": t.days.mean(),
        "win_streak": streak(win),
        "loss_streak": streak(loss),
        "mfe": t.mfe.max(),
        "mae": t.mae.min(),
        "largest_win": r.max(),
        "largest_loss": r.min(),
        "reselection_exits": (t.reason == "reselection").sum(),
    }


def rolling(nav, months):
    past = nav.reindex(nav.index - pd.DateOffset(months=months), method="ffill")
    return (nav / past.to_numpy()) ** (12 / months) - 1


def robustness(nav, t, cfg, held):
    yr = calendar(nav, cfg.capital, "Y")
    q = calendar(nav, cfg.capital, "Q")

    pnl = pd.concat(
        [t.get("pnl", pd.Series(dtype=float)), held.get("pnl", pd.Series(dtype=float))]
    )

    def exclude(n):
        profits = pnl.astype(float).clip(lower=0).nlargest(n).sum()
        return (nav.iloc[-1] - profits) / cfg.capital - 1

    r = returns(nav, cfg.capital).to_numpy()
    rng = np.random.default_rng(cfg.seed)
    block = min(20, len(r))
    starts = rng.integers(0, len(r) - block + 1, (1000, int(np.ceil(len(r) / block))))
    samples = r[(starts[:, :, None] + np.arange(block)).reshape(1000, -1)[:, : len(r)]]
    lo, hi = np.quantile(
        (samples + 1).prod(1) ** (365.25 / ((nav.index[-1] - nav.index[0]).days + 1))
        - 1,
        [0.025, 0.975],
    )
    return {
        "ex_best": exclude(1),
        "ex_top5": exclude(5),
        "ex_best_year": (yr.drop(yr.idxmax()) + 1).prod() - 1,
        "profitable_years": (yr > 0).mean(),
        "profitable_quarters": (q > 0).mean(),
        "worst_12m": rolling(nav, 12).min(),
        "bootstrap_cagr_low": lo,
        "bootstrap_cagr_high": hi,
    }


def metrics(res, cfg, index=None):
    e = res.equity
    peak = 0
    if len(res.positions):
        peak = (res.positions.value / res.positions.date.map(e.equity)).max()
    return (
        performance(e.equity, cfg.capital, index)
        | trades(res.trades)
        | {
            "exposure": e.exposure.mean(),
            "max_stock_weight": peak,
            "turnover": e.turnover.iloc[-1] / e.equity.mean(),
            "cost": e.cost.iloc[-1],
        }
    )


def paired_test(a, b):
    """Two-sided paired label swaps of (wins, closed trades) within whole cycles."""
    a, b = np.asarray(a), np.asarray(b)

    def difference(x, y):
        w, n = x.sum(axis=0)
        v, k = y.sum(axis=0)
        return v / k - w / n if n and k else np.nan

    delta = difference(a, b)
    if not np.isfinite(delta):
        return np.nan
    draws = []
    for pattern in product((False, True), repeat=len(a)):
        use = np.array(pattern)[:, None]
        draws.append(difference(np.where(use, a, b), np.where(use, b, a)))
    draws = np.array(draws)
    return np.mean(abs(draws[np.isfinite(draws)]) >= abs(delta) - 1e-12)
