"""Monthly momentum signals and whole-share targets. Money is integer paise."""

from collections import Counter
from fractions import Fraction

DEFAULT_CONTRIBUTION = 30_000 * 100
START = "2027-01"
STRATEGY_ID = "staggered_monthly_momentum"
LEGACY_STRATEGY_ID = "staggered_c6"
DISPLAY_NAME = "Staggered Monthly Momentum"


def signals(history, members, held):
    """Inputs are aligned oldest-first, including the signal month's close."""
    above, scores = set(), {}
    for key in members | held:
        closes = history.get(key, [])
        if len(closes) != 11 or not all(closes[-8:]):
            if key in held:
                raise ValueError(f"Missing trend data for holding {key}")
            continue
        if 8 * closes[-1] > sum(closes[-8:]):
            above.add(key)
            if key in members and all(closes):
                scores[key] = closes[-1] / closes[0] - 1
    return above, sorted(scores, key=lambda key: (-scores[key], key)), scores


def targets(slots, reset, above, ranking):
    # Reserve every survivor before allocating vacancies, even if its rank fell.
    chosen = [
        None if reset or slot["id"] not in above else slot["id"] for slot in slots
    ]
    for i, key in enumerate(chosen):
        if key is None:
            chosen[i] = next((s for s in ranking if s not in chosen), None)
    return chosen


def trade_fee(value, bps):
    return (value * bps + 9999) // 10000


def allocate(
    slots, chosen, reset, get_price, bps, *, contribution=DEFAULT_CONTRIBUTION
):
    """Charge only changes within a batch. Carry cash separately in each slot."""

    def fee(value):
        return trade_fee(value, bps)

    def value(slot):
        return slot["qty"] * get_price(slot["id"]) if slot["qty"] else 0

    old = {slot["id"]: slot["qty"] for slot in slots if slot["id"]}
    if reset:
        # Reserve exit fees, then divide the net proceeds across three slots.
        proceeds = contribution + sum(value(s) + s["cash"] for s in slots)
        proceeds -= sum(
            fee(q * get_price(k)) for k, q in old.items() if k not in chosen
        )
        budgets = [proceeds // 3 + int(i < proceeds % 3) for i in range(3)]
    result = []
    for i, (slot, key) in enumerate(zip(slots, chosen)):
        if not reset and slot["id"] == key:
            result.append(slot.copy())
            continue
        if reset:
            budget = budgets[i]
        else:
            gross = value(slot)
            budget = slot["cash"] + gross - fee(gross)
        qty = 0
        if key:
            price = get_price(key)
            previous = old.get(key, 0)
            # Find the largest integer quantity fitting both cost and commission.
            lo, hi = 0, budget // price + 1
            while lo < hi:
                mid = (lo + hi) // 2
                if mid * price + fee(abs(previous - mid) * price) <= budget:
                    lo = mid + 1
                else:
                    hi = mid
            qty = lo - 1
            if qty < 0:
                raise ValueError("Insufficient slot budget to pay sale costs")
            budget -= qty * price + fee(abs(previous - qty) * price)
        result.append({"id": key if qty else None, "qty": qty, "cash": budget})
    return result


def holdings(batches):
    quantities = Counter()
    for slots in batches.values():
        for slot in slots:
            if slot["qty"]:
                quantities[slot["id"]] += slot["qty"]
    return quantities


def adjust(batches, factors):
    """Convert the previous session's raw quantities into current share units."""
    for slots in batches.values():
        for slot in slots:
            if slot["id"]:
                old, new = factors(slot["id"])
                qty = slot["qty"] * Fraction(str(new)) / Fraction(str(old))
                rounded = round(qty)
                if rounded <= 0 or abs(qty - rounded) > 1e-6:
                    raise ValueError(f"Reconcile fractional action for {slot['id']}")
                slot["qty"] = rounded
