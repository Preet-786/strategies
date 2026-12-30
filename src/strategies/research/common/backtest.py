"""Signals on a daily close, fills at the next open. No look-ahead."""

import numpy as np
import pandas as pd

COLUMNS = ["entry", "exit", "entry_price", "exit_price", "reason"]


def stock_trades(day, open_, high, low, close, entry, exit_, *, max_hold, target=None, stop=None):
    """Sequential trades for one stock. `day` holds market session numbers of its bars."""
    trades = []
    n = len(day)
    i = 0
    while i < n - 1:
        # An order only lives for the next market session.
        if not entry[i] or day[i + 1] != day[i] + 1:
            i += 1
            continue
        start = i + 1
        price = open_[start]
        for k in range(start, n):
            # Resting orders. If both could fill in one bar, assume the stop did.
            if stop and low[k] <= price * (1 - stop):
                out, fill, reason = k, min(open_[k], price * (1 - stop)), "stop"
                break
            if target and high[k] >= price * (1 + target):
                out, fill, reason = k, max(open_[k], price * (1 + target)), "target"
                break
            timed = k - start + 1 >= max_hold
            if (exit_[k] or timed) and k + 1 < n:
                out, fill, reason = k + 1, open_[k + 1], "signal" if exit_[k] else "time"
                break
        else:
            trades.append((day[start], -1, price, np.nan, "open"))
            break
        trades.append((day[start], day[out], price, fill, reason))
        # A new signal may appear on the close of the exit session.
        i = max(out, i + 1)
    return trades


def net_return(entry_price, exit_price, cost):
    return exit_price * (1 - cost) / (entry_price * (1 + cost)) - 1


def rank_stocks(trades, mark, first, cutoff, members, *, by, n, min_trades, cost):
    """Top n from trades entered in [first, cutoff]. Unfinished ones are marked at the cutoff."""
    t = trades[(trades.entry >= first) & (trades.entry <= cutoff)]
    if t.empty:
        return np.array([], dtype=int)
    t = t[members[t.stock.to_numpy()]]
    done = (t.exit >= 0) & (t.exit <= cutoff)
    price = np.where(done, t.exit_price, mark[cutoff, t.stock.to_numpy()])
    r = net_return(t.entry_price.to_numpy(), price, cost)
    g = (
        pd.DataFrame({"stock": t.stock, "win": r > 0, "log": np.log1p(r)})
        .groupby("stock")
        .agg(trades=("win", "size"), win_rate=("win", "mean"), total=("log", "sum"))
    )
    g = g[g.trades >= min_trades]
    order = ["win_rate", "total"] if by == "win_rate" else ["total", "win_rate"]
    return g.sort_values(order, ascending=False, kind="stable").head(n).index.to_numpy()


def portfolio(trades, mark, start, end, *, slots, cost, priority):
    """Equal slots of equity/slots. Extra signals on a day go to the most liquid names."""
    due = {d: g for d, g in trades[(trades.entry >= start) & (trades.entry < end)].groupby("entry")}
    cash, book, equity, taken = 1.0, {}, [], []
    value = 1.0
    for i in range(start, end):
        for stock, (qty, out, price) in list(book.items()):
            if out == i:
                cash += qty * price * (1 - cost)
                del book[stock]
        if i in due:
            g = due[i]
            order = np.argsort(-priority[i - 1, g.stock.to_numpy()], kind="stable")
            for row in g.iloc[order].itertuples():
                if len(book) >= slots or row.stock in book:
                    continue
                spend = min(value / slots, cash)
                if spend <= 1e-9:
                    break
                qty = spend / (row.entry_price * (1 + cost))
                cash -= spend
                taken.append(row.Index)
                if row.exit == i:
                    cash += qty * row.exit_price * (1 - cost)
                else:
                    book[row.stock] = (qty, row.exit, row.exit_price)
        value = cash + sum(qty * mark[i, stock] for stock, (qty, _, _) in book.items())
        equity.append(value)
    return np.array(equity), taken


def trade_stats(trades, cost):
    t = trades[trades.exit >= 0]
    r = pd.Series(net_return(t.entry_price.to_numpy(), t.exit_price.to_numpy(), cost))
    win = r > 0
    loss = -r[~win].sum()
    return {
        "trades": len(r),
        "win_rate": win.mean(),
        "avg_hold_sessions": float((t.exit - t.entry).mean()),
        "avg_win": r[win].mean(),
        "avg_loss": r[~win].mean(),
        "avg_trade": r.mean(),
        "profit_factor": r[win].sum() / loss if loss > 0 else np.nan,
        "worst_trade": r.min(),
    }
