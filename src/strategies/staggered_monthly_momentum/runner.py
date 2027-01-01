"""Read the repository's daily prices and run a single monthly transition."""

from copy import deepcopy
from decimal import Decimal
from math import prod
from pathlib import Path

import numpy as np
import pandas as pd

from data_fetch.stock_data.adjust import price_events
from utils.index_constituents import (
    NIFTY_500,
    NIFTY_500_MAX_AGE_DAYS,
    equity_symbols,
    load_equity_snapshot,
    parse_members,
)
from utils.mongo import connect

from .fills import ExecutionDraft, portfolio_summary, price_reference
from .strategy import (
    DEFAULT_CONTRIBUTION,
    DISPLAY_NAME,
    LEGACY_STRATEGY_ID,
    START,
    STRATEGY_ID,
    adjust,
    allocate,
    holdings,
    signals,
    targets,
)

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


def load_session_factors(signal, execution):
    """Known share-count adjustments between the signal and intended fill dates."""
    db = connect()
    with db.client:
        affected = db.CorporateActions.distinct(
            "stockId",
            {
                "exDate": {
                    "$gt": signal.to_pydatetime(),
                    "$lte": execution.to_pydatetime(),
                },
                "priceFactor": {"$ne": 1.0},
            },
        )
        return {
            str(stock_id): prod(
                event["factor"]
                for event in price_events(db, stock_id)
                if signal.date() < event["exDate"].date() <= execution.date()
            )
            for stock_id in affected
        }


def membership(source, as_of):
    """Use the signal month's MongoDB snapshot unless a CSV is supplied."""
    if source is None:
        db = connect()
        try:
            return load_equity_snapshot(
                db, as_of.date(), max_age_days=NIFTY_500_MAX_AGE_DAYS
            )
        finally:
            db.client.close()
    data = pd.read_csv(source, dtype=str, keep_default_na=False)
    if "universe" in data:
        data = data[data.universe == NIFTY_500]
    if "date" in data:
        dates = pd.to_datetime(data.date)
        latest = dates[dates <= as_of].max()
        data = data[dates == latest]
        if pd.isna(latest) or latest.to_period("M") != as_of.to_period("M"):
            raise ValueError(
                "Provide a current Nifty 500 snapshot for the signal month"
            )
    return equity_symbols(parse_members(data.to_dict("records")))


def run(
    frame,
    members,
    as_of,
    state=None,
    execute_on=None,
    bps=20,
    *,
    contribution=DEFAULT_CONTRIBUTION,
    prepare_execution=False,
    session_factors=None,
):
    month = as_of.to_period("M") + 1
    if not 0 <= bps < 10000:
        raise ValueError("Cost must be in [0, 10000) basis points")
    if type(contribution) is not int or contribution < 0:
        raise ValueError("Contribution must be a non-negative amount in paise")
    if prepare_execution and execute_on is None:
        raise ValueError("Select the first trading session to prepare execution.")
    if state is None:
        if str(month) != START:
            raise ValueError(f"Start in {START} or supply the preceding paper state")
        batches = {}
    else:
        if state["month"] != str(month - 1) or state["strategy"] not in (
            STRATEGY_ID,
            LEGACY_STRATEGY_ID,
        ):
            raise ValueError(f"Expected previous month's {DISPLAY_NAME} paper state")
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
    observed_sessions = set(rows.date)
    if as_of not in observed_sessions:
        raise ValueError(
            f"No stock prices are available for the {as_of.date()} signal session."
        )
    if last not in observed_sessions and not prepare_execution:
        raise ValueError(
            f"No stock prices are available for the {last.date()} execution session."
        )
    future = rows.loc[rows.date > as_of, "date"]
    if execute_on is not None and (future.dt.to_period("M") != month).any():
        raise ValueError("Signal day is not the last trading session")
    if execute_on is not None and not future.empty and future.min() != execute_on:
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
    prices = index.loc[last] if last in observed_sessions else signal.iloc[:0]
    opening_ids = set(prices.index)
    if prepare_execution:
        usable = prices.loc[
            np.isfinite(prices.open)
            & (prices.open > 0)
            & np.isfinite(prices.adjFactor)
            & (prices.adjFactor > 0)
        ]
        opening_ids = set(usable.index)
        fallback = signal.loc[~signal.index.isin(opening_ids)]
        factors = pd.Series(session_factors or {}, dtype="float64").reindex(
            fallback.index, fill_value=1.0
        )
        prices = pd.concat(
            [
                usable,
                fallback.assign(
                    open=fallback.close * factors,
                    adjFactor=fallback.adjFactor / factors,
                ),
            ]
        )

    def row(day, key):
        if (day, key) not in index.index:
            raise ValueError(f"Missing {key} on {day.date()}")
        return index.loc[(day, key)]

    def execution_quote(key):
        if key not in prices.index:
            raise ValueError(f"Missing {key} on {last.date()}")
        return prices.loc[key]

    if state:
        prior = pd.Timestamp(state["executed"])
        if prior.to_period("M") != month - 1:
            raise ValueError("Invalid prior execution date")
        adjust(
            batches,
            lambda key: (row(prior, key).adjFactor, execution_quote(key).adjFactor),
        )

    def price(key):
        bar = execution_quote(key)
        amount = bar.open if execute_on is not None else bar.close
        if not np.isfinite(amount) or amount <= 0:
            raise ValueError(f"Invalid price for {key}")
        return round(Decimal(str(amount)) * 100)

    before = holdings(batches)
    anniversary = f"{month.month:02}"
    batches.setdefault(
        anniversary, [{"id": None, "qty": 0, "cash": 0} for _ in range(3)]
    )
    if prepare_execution:
        previous = deepcopy(batches)
    for batch, slots in batches.items():
        reset = batch == anniversary
        selection = targets(slots, reset, above, ranking)
        batches[batch] = allocate(
            slots, selection, reset, price, bps, contribution=contribution
        )
    after = holdings(batches)
    orders = []
    blocked = []
    planned_ids = set(before) | set(after)
    missing_open = planned_ids - opening_ids if prepare_execution else set()
    for key in sorted(planned_ids):
        change = after[key] - before[key]
        if not change:
            continue
        bar = prices.loc[key]
        if (
            execute_on is not None
            and key in opening_ids
            and (not bar.volume > 0 or not bar.high > bar.low)
        ):
            if not prepare_execution:
                raise ValueError(f"Review blocked trade for {key}. No state advanced")
            blocked.append(bar.symbol)
        orders.append(
            {
                "stockId": key,
                "symbol": bar.symbol,
                "side": "BUY" if change > 0 else "SELL",
                "shares": abs(change),
                "price_inr": price(key) / 100,
            }
        )
    report = {
        "month": str(month),
        "signal": str(as_of.date()),
        "contribution_inr": contribution / 100,
        "mode": "opening_plan"
        if prepare_execution
        else "paper"
        if execute_on is not None
        else "preview",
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
        **portfolio_summary(batches, price, lambda key: prices.at[key, "symbol"]),
    }
    next_state = {
        "strategy": STRATEGY_ID,
        "month": str(month),
        "executed": str(last.date()),
        "batches": batches,
    }
    if prepare_execution:
        report["price_reference"] = price_reference(planned_ids, opening_ids)
        quotes = prices[["symbol", "open"]].assign(
            has_open=prices.index.isin(opening_ids)
        )
        return report, ExecutionDraft(
            next_state,
            previous,
            quotes.to_dict("index"),
            contribution,
            bps,
            tuple(blocked),
            has_opening_prices=bool(opening_ids),
            missing_opening_prices=tuple(
                sorted(prices.at[key, "symbol"] for key in missing_open)
            ),
        )
    return report, next_state if execute_on is not None else None
