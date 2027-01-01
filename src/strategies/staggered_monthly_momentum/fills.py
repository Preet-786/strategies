"""Reconcile explicitly entered fills against the monthly batch portfolio."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal, DecimalException
from math import isfinite

from .strategy import holdings, trade_fee


def decimal_units(value, label, scale=1, minimum=0):
    try:
        amount = Decimal(str(value)) * scale
    except DecimalException as error:
        raise ValueError(f"Enter a valid {label}.") from error
    if (
        not amount.is_finite()
        or amount < minimum
        or amount != amount.to_integral_value()
    ):
        raise ValueError(f"Enter a valid {label}.")
    return int(amount)


def portfolio_summary(batches, price, symbol):
    quantities = holdings(batches)
    cash = sum(slot["cash"] for slots in batches.values() for slot in slots)
    values = {key: price(key) * qty for key, qty in quantities.items()}
    nav = cash + sum(values.values())
    return {
        "cash_inr": cash / 100,
        "value_inr": nav / 100,
        "holdings": [
            {
                "stockId": key,
                "symbol": symbol(key),
                "shares": qty,
                "weight_pct": round(values[key] * 100 / nav, 2),
            }
            for key, qty in quantities.items()
        ],
    }


def price_reference(keys, opening_ids):
    if not opening_ids or (keys and not keys.intersection(opening_ids)):
        return "signal_close"
    return "mixed" if keys - opening_ids else "opening"


@dataclass
class ExecutionDraft:
    simulated_state: dict
    previous: dict
    quotes: dict
    contribution: int
    bps: int
    blocked: tuple
    has_opening_prices: bool
    missing_opening_prices: tuple

    @property
    def anniversary(self):
        return self.simulated_state["month"][-2:]

    def symbol(self, stock_id):
        return self.quotes[stock_id]["symbol"] if stock_id else ""

    def rows(self):
        rows = []
        for batch, slots in self.previous.items():
            after = self.simulated_state["batches"][batch]
            if batch == self.anniversary:
                # Reordering positions inside a reset batch does not create fills.
                old_ids = {slot["id"] for slot in slots if slot["id"]}
                retained = {slot["id"]: slot for slot in after if slot["id"] in old_ids}
                other = iter(slot for slot in after if slot["id"] not in retained)
                after = [
                    retained[slot["id"]] if slot["id"] in retained else next(other)
                    for slot in slots
                ]
            for position, (before, target) in enumerate(zip(slots, after, strict=True)):
                same = before["id"] == target["id"]
                sell = max(0, before["qty"] - target["qty"]) if same else before["qty"]
                buy = max(0, target["qty"] - before["qty"]) if same else target["qty"]
                if batch == self.anniversary or sell or buy:
                    rows.append(
                        {
                            "batch": batch,
                            "slot": position + 1,
                            "held_symbol": self.symbol(before["id"]),
                            "held_shares": before["qty"],
                            "sell_shares": sell,
                            "sell_price": None,
                            "buy_symbol": self.symbol(target["id"]) if buy else "",
                            "buy_shares": buy,
                            "buy_price": None,
                        }
                    )
        return rows

    def execute(self, report, edits):
        batches = deepcopy(self.previous)
        fills = []
        by_symbol = defaultdict(list)
        for key, bar in self.quotes.items():
            by_symbol[bar["symbol"]].append(key)

        for row, edited in zip(self.rows(), edits, strict=True):
            batch, position = row["batch"], row["slot"]
            slot = batches[batch][position - 1]
            try:
                sell = decimal_units(edited["sell_shares"], "whole-share sell quantity")
                buy = decimal_units(edited["buy_shares"], "whole-share buy quantity")
                if sell > slot["qty"]:
                    raise ValueError(
                        "Sell quantity exceeds the shares held in this slot."
                    )
                if sell:
                    slot["cash"] += self.record_fill(
                        fills, batch, slot["id"], "SELL", sell, edited["sell_price"]
                    )
                    slot["qty"] -= sell
                    if not slot["qty"]:
                        slot["id"] = None
                if buy:
                    symbol = str(edited["buy_symbol"]).strip().upper()
                    matches = by_symbol[symbol]
                    if len(matches) != 1:
                        raise ValueError(
                            f"Enter a unique NSE symbol with an available quote: {symbol or '(blank)'}."
                        )
                    key = matches[0]
                    if slot["qty"] and slot["id"] != key:
                        raise ValueError(
                            "Sell the remaining holding in this slot before buying a different symbol."
                        )
                    slot["cash"] -= self.record_fill(
                        fills, batch, key, "BUY", buy, edited["buy_price"]
                    )
                    slot["id"] = key
                    slot["qty"] += buy
            except ValueError as error:
                raise ValueError(f"Batch {batch}, slot {position}. {error}") from error
            if batch != self.anniversary and slot["cash"] < 0:
                raise ValueError(
                    f"Batch {batch}, slot {position} has insufficient cash."
                )

        monthly = batches[self.anniversary]
        cash = self.contribution + sum(slot["cash"] for slot in monthly)
        if cash < 0:
            raise ValueError(
                f"Batch {self.anniversary} has insufficient cash for these fills."
            )
        share, residual = divmod(cash, len(monthly))
        for position, slot in enumerate(monthly):
            slot["cash"] = share + (position < residual)
        for batch, slots in batches.items():
            keys = [slot["id"] for slot in slots if slot["id"]]
            if len(keys) != len(set(keys)):
                raise ValueError(
                    f"Enter each stock in only one slot within batch {batch}."
                )

        def mark(key):
            amount = self.quotes[key]["open"]
            if amount is None or not isfinite(amount) or amount <= 0:
                raise ValueError(f"Missing reference price for {self.symbol(key)}.")
            return round(Decimal(str(amount)) * 100)

        opening_ids = {key for key, quote in self.quotes.items() if quote["has_open"]}
        return (
            {
                **report,
                "mode": "manual",
                "price_reference": price_reference(set(holdings(batches)), opening_ids),
                "orders": sorted(fills, key=lambda fill: fill["side"], reverse=True),
                **portfolio_summary(batches, mark, self.symbol),
            },
            {**self.simulated_state, "batches": batches, "fills": fills},
        )

    def record_fill(self, fills, batch, key, side, qty, entered_price):
        price = decimal_units(entered_price, f"{side.lower()} price in rupees", 100, 1)
        gross = qty * price
        fee = trade_fee(gross, self.bps)
        fills.append(
            {
                "batch": batch,
                "stockId": key,
                "symbol": self.symbol(key),
                "side": side,
                "shares": qty,
                "price_inr": price / 100,
            }
        )
        return gross - fee if side == "SELL" else gross + fee
