"""Read the repository's daily prices and run a single monthly transition."""

from copy import deepcopy
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

from .strategy import CONTRIBUTION, START, adjust, allocate, holdings, signals, targets

FIELDS = [
    "date",
    "stockId",
    "symbol",
    "close",
    "open",
    "adjFactor",
    "volume",
    "high",
    "low",
]


def load_prices(snapshot, first, last):
    if snapshot:
        return pd.read_parquet(Path(snapshot) / "prices.parquet", columns=FIELDS)
    from utils.mongo import connect

    db = connect()
    try:
        query = {
            "date": {
                "$gte": (first - pd.Timedelta(days=1)).to_pydatetime(),
                "$lt": (last + pd.Timedelta(days=1)).to_pydatetime(),
            }
        }
        cursor = db.StockPriceDaily.find(query, {"_id": 0, **dict.fromkeys(FIELDS, 1)})
        return pd.DataFrame.from_records(cursor, columns=FIELDS)
    finally:
        db.client.close()


def membership(path, as_of):
    """A complete NSE constituent CSV or repository membership snapshots."""
    data = pd.read_csv(path, dtype=str, keep_default_na=False)
    if "universe" in data:
        data = data[data.universe == "NIFTY_500"]
    if "date" in data:
        dates = pd.to_datetime(data.date)
        latest = dates[dates <= as_of].max()
        data = data[dates == latest]
        if pd.isna(latest) or latest.to_period("M") != as_of.to_period("M"):
            raise ValueError(
                "Provide a current Nifty 500 snapshot for the signal month"
            )
    key = "Symbol" if "Symbol" in data else "symbol"
    symbols = set(data[key].str.strip())
    if len(data) != 500 or len(symbols) != 500 or "" in symbols:
        raise ValueError("Expected 500 distinct Nifty 500 symbols")
    return symbols


def run(frame, members, as_of, state=None, execute_on=None, bps=20):
    month = as_of.to_period("M") + 1
    if not 0 <= bps < 10000:
        raise ValueError("Cost must be in [0, 10000) basis points")
    if state is None:
        if str(month) != START:
            raise ValueError(f"Start in {START} or supply the preceding paper state")
        batches = {}
    else:
        if state["month"] != str(month - 1) or state["strategy"] != "staggered_c6":
            raise ValueError("Expected previous month's C6 paper state")
        batches = deepcopy(state["batches"])
    last = execute_on if execute_on is not None else as_of
    if execute_on is not None and execute_on.to_period("M") != month:
        raise ValueError("Execution must be in the following month")
    months = pd.period_range(end=month - 1, periods=11, freq="M")
    dates = (
        pd.to_datetime(frame.date, utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .dt.normalize()
    )
    if ((dates > as_of) & (dates < month.start_time)).any():
        raise ValueError("A later signal-month session exists")
    rows = frame.assign(date=dates, stockId=frame.stockId.astype(str))
    rows = rows[rows.date.between(months[0].start_time, last)]
    if rows.duplicated(["date", "stockId"]).any():
        raise ValueError("Duplicate stockId/session")
    if rows.empty or last not in set(rows.date):
        raise ValueError("Requested session unavailable")
    future = rows.loc[rows.date > as_of, "date"]
    if execute_on is not None and (future.dt.to_period("M") != month).any():
        raise ValueError("Signal day is not the last trading session")
    if execute_on is not None and future.min() != execute_on:
        raise ValueError("Use the first trading session after the signal")
    index = rows.set_index(["date", "stockId"])
    signal = index.loc[as_of]
    active = signal[signal.symbol.isin(members)]
    if len(active) != len(members) or active.symbol.duplicated().any():
        missing = sorted(members - set(active.symbol))
        raise ValueError(f"Incomplete or ambiguous signal coverage. Missing {missing}")
    held = set(holdings(batches))
    universe = set(active.index)
    closes = rows[rows.date <= as_of]
    ends = closes.groupby(closes.date.dt.to_period("M")).date.max().reindex(months)
    if ends.isna().any():
        raise ValueError("Need 11 complete monthly observations")
    data = closes[closes.date.isin(ends) & closes.stockId.isin(universe | held)]
    if (
        not np.isfinite(data[["close", "adjFactor"]]).all().all()
        or (data[["close", "adjFactor"]] <= 0).any().any()
    ):
        raise ValueError("Invalid prices or adjustment factors")
    history = {}
    for key, group in data.groupby("stockId"):
        values = {
            r.date: Decimal(str(r.close)) * Decimal(str(r.adjFactor))
            for r in group.itertuples()
            if r.volume > 0
        }
        history[key] = [values.get(day) for day in ends]
    above, ranking, scores = signals(history, universe, held)
    prices = index.loc[last]

    def row(day, key):
        if (day, key) not in index.index:
            raise ValueError(f"Missing {key} on {day.date()}")
        return index.loc[(day, key)]

    if state:
        prior = pd.Timestamp(state["executed"])
        if prior.to_period("M") != month - 1:
            raise ValueError("Invalid prior execution date")
        adjust(
            batches, lambda key: (row(prior, key).adjFactor, row(last, key).adjFactor)
        )

    def price(key):
        bar = row(last, key)
        amount = bar.open if execute_on is not None else bar.close
        if not np.isfinite(amount) or amount <= 0:
            raise ValueError(f"Invalid price for {key}")
        return round(Decimal(str(amount)) * 100)

    before = holdings(batches)
    anniversary = f"{month.month:02}"
    batches.setdefault(
        anniversary, [{"id": None, "qty": 0, "cash": 0} for _ in range(3)]
    )
    for batch, slots in batches.items():
        reset = batch == anniversary
        selection = targets(slots, reset, above, ranking)
        batches[batch] = allocate(slots, selection, reset, price, bps)
    after = holdings(batches)
    orders = []
    for key in sorted(set(before) | set(after)):
        change = after[key] - before[key]
        if not change:
            continue
        bar = prices.loc[key]
        if execute_on is not None and (not bar.volume > 0 or not bar.high > bar.low):
            raise ValueError(f"Review blocked trade for {key}. No state advanced")
        orders.append(
            {
                "stockId": key,
                "symbol": bar.symbol,
                "side": "BUY" if change > 0 else "SELL",
                "shares": abs(change),
                "price_inr": price(key) / 100,
            }
        )
    cash = sum(slot["cash"] for slots in batches.values() for slot in slots)
    nav = cash + sum(price(key) * qty for key, qty in after.items())
    report = {
        "month": str(month),
        "signal": str(as_of.date()),
        "contribution_inr": CONTRIBUTION / 100,
        "mode": "paper" if execute_on is not None else "preview",
        "cost_bps": bps,
        "ranked_count": len(ranking),
        "top3": [
            {
                "symbol": signal.loc[k, "symbol"],
                "stockId": k,
                "momentum_pct": round(float(scores[k]) * 100, 4),
            }
            for k in ranking[:3]
        ],
        "orders": sorted(orders, key=lambda o: o["side"], reverse=True),
        "cash_inr": cash / 100,
        "value_inr": nav / 100,
        "holdings": [
            {
                "stockId": k,
                "symbol": prices.loc[k, "symbol"],
                "shares": q,
                "weight_pct": round(q * price(k) * 100 / nav, 2),
            }
            for k, q in after.items()
        ],
    }
    next_state = {
        "strategy": "staggered_c6",
        "month": str(month),
        "executed": str(last.date()),
        "batches": batches,
    }
    return report, next_state if execute_on is not None else None
