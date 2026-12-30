"""Event-driven daily execution. Signal policies see only completed weeks."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .ranking import ranking, schedule
from .rules import Policy, choose, weights


@dataclass
class Position:
    opened: int
    qty: float
    basis: float
    fraction: float
    peak: float
    peak_close: float
    stop: float
    high: float
    low: float
    booked: bool = False
    triggered: bool = False
    income: float = 0
    fill_price: float = 0
    volume_pending: bool = False
    exit_reason: str = "signal"


@dataclass
class Result:
    equity: pd.DataFrame
    trades: pd.DataFrame
    positions: pd.DataFrame
    orders: pd.DataFrame
    rankings: pd.DataFrame
    decisions: pd.DataFrame


class Book:
    def __init__(self, m, cfg):
        self.m, self.cfg = m, cfg
        self.cash = cfg.capital
        self.cost = self.turnover = 0.0
        self.unsettled = {}
        self.pos = {}
        self.budget = {}
        self.trades = []
        self.orders = []
        self.positions = []
        self.daily = []
        self.decisions = []

    def value(self, i, opening=False):
        m = self.m
        if opening:
            prices = np.where(m.traded[i], m.open[i], m.mark[i - 1])
        else:
            prices = m.mark[i]
        return (
            self.cash
            + sum(self.unsettled.values())
            + sum(p.qty * prices[j] for j, p in self.pos.items())
        )

    def log(self, i, j, side, reason, price=0, qty=0, fees=0):
        m = self.m
        self.orders.append(
            {
                "date": m.days[i],
                "signal_week": m.weeks[m.wi[i] - 1],
                "stockId": m.ids[j],
                "symbol": m.symbols.iat[i, j],
                "side": side,
                "reason": reason,
                "price": price,
                "quantity": qty,
                "raw_price": price / m.scale[i, j]
                if np.isfinite(m.scale[i, j])
                else None,
                "raw_quantity": qty * m.scale[i, j],
                "sector": self.labels.sector.iat[j],
                "segment": self.labels.segment.iat[j],
                "fees": fees,
                "cash": self.cash,
            }
        )

    def sell(self, i, j, target, price, reason):
        m, cfg = self.m, self.cfg
        p = self.pos[j]
        ratio = (p.fraction - target) / p.fraction
        q = p.qty * ratio
        if cfg.mode == "realistic" and target > 0:
            q = np.floor(q * m.scale[i, j]) / m.scale[i, j]
            if q <= 0:
                return
            ratio = q / p.qty
        gross = q * price
        _, rate, dp = cfg.fees(m.days[i])
        fee = min(gross, gross * rate + dp) if reason != "terminal" else 0.0
        proceeds = gross - fee
        if cfg.settlement_days:
            date = i + cfg.settlement_days
            self.unsettled[date] = self.unsettled.get(date, 0) + proceeds
        else:
            self.cash += proceeds
        self.budget[j] = self.budget.get(j, 0) + proceeds
        self.cost += fee
        self.turnover += gross
        basis = p.basis * ratio
        pnl = proceeds + p.income * ratio - basis
        entry = p.basis / p.qty
        self.trades.append(
            {
                "stockId": m.ids[j],
                "symbol": m.symbols.iat[i, j],
                "entry": m.days[p.opened],
                "exit": m.days[i],
                "days": (m.days[i] - m.days[p.opened]).days,
                "basis": basis,
                "proceeds": proceeds,
                "income": p.income * ratio,
                "pnl": pnl,
                "trade_return": pnl / basis,
                "mfe": max(p.high, price) / entry - 1,
                "mae": min(p.low, price) / entry - 1,
                "reason": reason,
            }
        )
        self.log(i, j, "sell", reason, price, q, fee)
        if target == 0:
            del self.pos[j]
        else:
            p.qty -= q
            p.basis -= basis
            p.income *= 1 - ratio
            p.fraction = target

    def buy(self, i, j, target, equity, stop):
        m, cfg = self.m, self.cfg
        p = self.pos.get(j)
        fraction = p.fraction if p else 0.0
        budget = self.budget[j] * (target - fraction) / (1 - fraction)
        price = m.open[i, j]
        fee = cfg.fees(m.days[i])[0]
        funds = min(budget, self.cash)
        if cfg.mode == "realistic":
            liquidity = m.turnover[i - 1, j]
            funds = (
                min(funds, cfg.participation * liquidity)
                if np.isfinite(liquidity)
                else 0
            )
        if cfg.sizing == "fixed_risk":
            if not 0 < stop < price:
                raise ValueError("Invalid initial stop")
            funds = min(funds, equity * cfg.risk * price / (price - stop))
        qty = funds / (price * (1 + fee))
        if cfg.mode == "realistic" or cfg.sizing == "fixed_risk":
            qty = np.floor(qty * m.scale[i, j]) / m.scale[i, j]
        if qty <= 1e-12:
            self.log(i, j, "unfilled", "cash, lot size or liquidity")
            return
        gross = price * qty
        charge = fee * gross
        self.cash -= gross + charge
        self.budget[j] -= gross + charge
        self.cost += charge
        self.turnover += gross
        if p:
            p.qty += qty
            p.basis += gross + charge
            p.fraction = target
        else:
            self.pos[j] = Position(
                i,
                qty,
                gross + charge,
                target,
                price,
                price,
                stop,
                price,
                price,
                fill_price=price,
            )
        self.log(i, j, "buy", "entry" if not p else "restore", price, qty, charge)

    def close_day(self, i, policy, labels):
        m, cfg = self.m, self.cfg
        k = m.wi[i] - 1
        for j, p in list(self.pos.items()):
            if not m.traded[i, j]:
                continue
            if cfg.intraday and m.low[i, j] <= p.stop:
                self.sell(i, j, 0, min(m.open[i, j], p.stop), "daily stop")
                continue
            p.peak = max(p.peak, m.high[i, j])
            p.high = max(p.high, m.high[i, j])
            p.low = min(p.low, m.low[i, j])
            p.peak_close = max(p.peak_close, m.close[i, j])
            if cfg.intraday:
                p.stop = max(p.stop, policy.stop(k, j, p.peak, p.peak_close))
        equity = self.value(i)
        cash = self.cash + sum(self.unsettled.values())
        if self.cash < -0.00001 or len(self.pos) > cfg.top_n or not np.isfinite(equity):
            raise ArithmeticError("Portfolio invariant violated")
        self.daily.append(
            {
                "date": m.days[i],
                "equity": equity,
                "cash": cash,
                "available": self.cash,
                "exposure": 1 - cash / equity,
                "turnover": self.turnover,
                "cost": self.cost,
                "regime": policy.states[k],
            }
        )
        for j, p in self.pos.items():
            self.positions.append(
                {
                    "date": m.days[i],
                    "stockId": m.ids[j],
                    "symbol": m.symbols.iat[i, j],
                    "quantity": p.qty,
                    "value": p.qty * m.mark[i, j],
                    "entry": m.days[p.opened],
                    "basis": p.basis,
                    "pnl": p.qty * m.mark[i, j] + p.income - p.basis,
                    "weight": p.qty * m.mark[i, j] / equity,
                    "sector": labels.sector.iat[j],
                    "segment": labels.segment.iat[j],
                    "stale": not m.traded[i, j],
                }
            )


def run(m, cfg, policy=None, ranker=ranking, *, until=None):
    """Replay up to an optional exclusive session boundary on a shared snapshot."""
    policy = policy or Policy(m, cfg)
    book = Book(m, cfg)
    boundaries = schedule(m, cfg)
    frames = []
    picks = []
    pending = {}
    targets = {}
    start = min(boundaries)
    end = m.days.searchsorted(until) if until is not None else len(m.days)
    if end <= start:
        raise ValueError("No sessions before evaluation cutoff")
    for i in range(start, end):
        day = m.days[i]
        k = m.wi[i] - 1
        if i > start:
            book.cash *= (1 + cfg.idle_rate) ** ((day - m.days[i - 1]).days / 365.25)
        book.cash += book.unsettled.pop(i, 0)
        if m.new_week[i]:
            if k < 0:
                raise ValueError("No complete signal week")
            book.labels = labels = m.labels(m.weeks[k])
        for j, amt in m.cashflows.get(i, {}).items():
            if j in book.pos:
                income = amt * book.pos[j].qty
                book.cash += income
                book.pos[j].income += income
                book.log(i, j, "income", "distribution", amt, book.pos[j].qty)
        for j, amt in m.terminal.get(i, {}).items():
            if j in book.pos:
                book.sell(i, j, 0, amt, "terminal")
            pending.pop(j, None)
        if m.new_week[i]:
            reset = i in boundaries
            if reset or (cfg.watchlist and cfg.refresh_watchlist):
                f = ranker(m, cfg, boundaries.get(i, m.weeks[k])).copy()
                picks = choose(m, cfg, f, i)
                f["selected"] = f.j.isin(picks)
                frames.append(f.reset_index())
            targets = {}
            for j, p in book.pos.items():
                if not cfg.intraday and cfg.exit in (
                    "atr",
                    "chandelier",
                    "partial",
                    "percent",
                ):
                    p.stop = max(p.stop, policy.stop(k, j, p.peak, p.peak_close))
                    p.triggered = m.mark[i - 1, j] < p.stop
                if cfg.exit == "partial" and m.mark[i - 1, j] >= p.basis / p.qty * (
                    1 + cfg.take_profit
                ):
                    p.booked = True
                if reset and (cfg.rebalance == "reset" or j not in picks):
                    pending[j] = (0.0, "reselection")
                else:
                    t = policy.target(k, j, p)
                    if t < p.fraction:
                        pending[j] = (t, p.exit_reason)
                    elif t > p.fraction:
                        targets[j] = t
            for j in picks:
                if j not in book.pos or pending.get(j, (1, None))[1] == "reselection":
                    t = policy.target(k, j, None)
                    if t > 0:
                        targets[j] = t
            for j in sorted(set(picks) | set(book.pos)):
                held = book.pos[j].fraction if j in book.pos else 0.0
                book.decisions.append(
                    {
                        "week_end": m.weeks[k],
                        "stockId": m.ids[j],
                        "symbol": m.symbols.iat[i - 1, j],
                        "selected": j in picks,
                        "regime": policy.states[k],
                        "aligned": policy.entry[k, j],
                        "below_ema21": policy.below[k, j],
                        "held_fraction": held,
                        "sell_to": pending[j][0] if j in pending else None,
                        "buy_to": targets.get(j),
                    }
                )
        for j, (target, reason) in list(pending.items()):
            if not m.traded[i, j]:
                book.log(i, j, "unfilled", "missing exit bar")
                continue
            book.sell(i, j, target, m.open[i, j], reason)
            del pending[j]
        equity = book.value(i, True)
        if i in boundaries:
            w = weights(m, cfg, k, picks)
            book.budget = {
                j: max(
                    0, equity * weight - (book.pos[j].basis if j in book.pos else 0.0)
                )
                for j, weight in w.items()
            }
            if not picks:
                book.orders.append(
                    {
                        "date": day,
                        "side": "cash",
                        "reason": "no eligible stocks",
                        "quantity": 0.0,
                        "price": 0.0,
                        "fees": 0.0,
                    }
                )
        for j, t in list(targets.items()):
            if j in pending:
                continue
            if j not in book.pos and len(book.pos) >= cfg.top_n:
                break
            if not m.traded[i, j]:
                book.log(i, j, "unfilled", "missing entry bar")
                continue
            if (
                cfg.price_filter == "point_in_time"
                and not m.raw_open[i, j] > cfg.min_price
            ):
                book.log(i, j, "unfilled", "price floor")
                del targets[j]
                continue
            if cfg.watchlist and j not in book.pos:
                book.budget[j] = equity * min(1 / cfg.top_n, cfg.max_weight)
            if cfg.sector_cap:
                same = [
                    s for s in book.pos if labels.sector.iat[s] == labels.sector.iat[j]
                ]
                used = sum(
                    book.pos[s].qty
                    * (m.open[i, s] if m.traded[i, s] else m.mark[i - 1, s])
                    for s in same
                )
                book.budget[j] = min(
                    book.budget[j], max(0, cfg.sector_cap * equity - used)
                )
            stop = policy.stop(k, j, m.open[i, j], m.open[i, j])
            book.buy(i, j, t, equity, stop)
            del targets[j]
        book.close_day(i, policy, labels)
    return Result(
        pd.DataFrame(book.daily).set_index("date"),
        pd.DataFrame(book.trades),
        pd.DataFrame(book.positions),
        pd.DataFrame(book.orders),
        pd.concat(frames, ignore_index=True),
        pd.DataFrame(book.decisions),
    )
