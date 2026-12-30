"""Audit cash and equity independently of the simulation."""

import numpy as np
import pandas as pd


def fill_cash(fills):
    return (
        fills.price * fills.quantity * np.where(fills.side == "buy", -1, 1) - fills.fees
    )


def reconcile(result, cfg):
    """Rebuild daily total cash from orders and NAV from independent position marks."""
    e = result.equity
    cash = pd.Series(cfg.capital, index=e.index)
    if len(result.orders):
        changes = fill_cash(result.orders).groupby(result.orders.date).sum()
        cash += changes.reindex(e.index, fill_value=0.0).cumsum()
    if cfg.idle_rate:
        days = e.index.to_series().diff().dt.days.fillna(0)
        cash += (
            e.available.shift().fillna(0) * ((1 + cfg.idle_rate) ** (days / 365.25) - 1)
        ).cumsum()
    positions = result.positions
    if len(positions):
        if positions.duplicated(["date", "stockId"]).any():
            raise ArithmeticError("Duplicate positions")
        values = positions.groupby("date").value.sum().reindex(e.index, fill_value=0.0)
    else:
        values = 0.0
    if not np.allclose(e.cash, cash, rtol=1e-10, atol=1e-6) or not np.allclose(
        e.equity, cash + values, rtol=1e-10, atol=1e-6
    ):
        raise ArithmeticError("Order ledger and equity disagree")
