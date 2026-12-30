"""Split, bonus and consolidation adjustment.

Actual prices are stored as fetched. Adjusted prices restate them per share as held today:
a row is multiplied by the factor of every later ex-date. Dividends, rights issues and
demergers are not adjusted for.
"""
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone

from bson.int64 import Int64
from pymongo import UpdateOne
from pymongo.errors import PyMongoError

from data_fetch.stock_data import nse_mcp

REFRESH_DAYS = 7  # ex-dates are announced ahead, so a weekly look is enough
LOOK_AHEAD = timedelta(days=365)
INFERRED = "INFERRED_SPLIT"
CONSOLIDATED = "INFERRED_CONSOLIDATION"
INFERRED_TYPES = (INFERRED, CONSOLIDATED)
RESTRUCTURING = ("demerger", "scheme", "arrangement", "capital reduction")
SPLIT_RATIOS = (5, 10, 20, 50, 100, 1000)  # smaller ones are too easily a real price fall
PRICES = ("open", "high", "low", "close", "prevClose")
NOT_EQUITY = ("ncrps", "preference", "debenture")  # "bonus" issues that leave the share count alone
FACE_VALUES = re.compile(r"from\s+r[se]\.?\s*([\d.]+).*?\bto\s+r[se]\.?\s*([\d.]+)", re.IGNORECASE)


def _midnight(day):
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


def adjustments(actions):
    """The corporate actions that change the price per share, oldest first."""
    found = set()
    for action in actions:
        kind, purpose = action["actionType"], action["purpose"]
        factor = action["adjustmentFactor"]
        if any(word in purpose.lower() for word in NOT_EQUITY):
            continue
        if "consolidation" in purpose.lower():
            # The server gives these a factor of 1, so take it from the face values.
            values = FACE_VALUES.search(purpose)
            factor = float(values[2]) / float(values[1]) if values else 1
        elif kind not in ("SPLIT", "BONUS"):
            continue
        if factor > 0 and factor != 1:
            found.add((action["exDate"], kind, float(factor), purpose))
    unique = {(ex, kind, factor): purpose for ex, kind, factor, purpose in found}
    return [{"exDate": _midnight(date.fromisoformat(ex)), "factor": factor, "purpose": purpose}
            for (ex, _, factor), purpose in sorted(unique.items())]


def adjusted_fields(row, events, today):
    """The adj* fields for one price row, given the symbol's adjustments."""
    day = row["date"].date()

    def factor(from_day):
        return math.prod(e["factor"] for e in events if from_day <= e["exDate"].date() <= today)

    later = float(factor(day + timedelta(days=1)))
    fields = {f"adj{name[0].upper()}{name[1:]}": round(row[name] * later, 4) for name in PRICES}
    # NSE's previous close on an ex-date is still on the old share count.
    # Where it was already restated (inferred consolidations), the ex-date does not count.
    restated = any(e.get("restated") and e["exDate"].date() == day for e in events)
    fields["adjPrevClose"] = round(row["prevClose"] * (later if restated else factor(day)), 4)
    fields["adjVolume"] = Int64(round(row["volume"] / later))
    fields["adjFactor"] = later
    return fields


def inferred_splits(rows, events, restructured=()):
    """Splits and consolidations visible in the prices but missing from the corporate actions.

    A 1:N split (ETF units) shows as the close falling to 1/N of the last one, within 10%,
    while NSE's previous close still shows the old price. A consolidation shows as NSE's
    previous close being a whole multiple of the last close. `restructured` holds the dates
    of demergers and the like, whose price falls are not splits.
    """
    rows = sorted(rows, key=lambda row: row["date"])
    known = [e["exDate"].date() for e in events]
    found = []
    for before, on in zip(rows, rows[1:]):
        day = on["date"].date()
        if (on["date"] - before["date"]).days > 10 or any(abs((ex - day).days) <= 7 for ex in known):
            continue
        restated = on["prevClose"] / before["close"]
        times = round(restated)
        if times >= 2 and abs(restated / times - 1) <= 0.005 and 0.7 <= on["close"] / on["prevClose"] <= 1.3:
            found.append({"exDate": _midnight(day), "factor": float(times), "restated": True,
                          "purpose": f"Inferred from price: {times}:1 consolidation"})
            continue
        if abs(restated - 1) > 0.01 or any(abs((other - day).days) <= 7 for other in restructured):
            continue
        ratio = on["close"] / before["close"]
        match = next((n for n in SPLIT_RATIOS if abs(ratio * n - 1) <= 0.1), None)
        if match:
            found.append({"exDate": _midnight(day), "factor": 1 / match,
                          "purpose": f"Inferred from price: 1:{match} split"})
    return found


def store_inferred_splits(db, symbol, rows):
    info = db.StockInfo.find_one({"symbol": symbol})
    now = datetime.now(timezone.utc)
    restructured = [a["exDate"].date() for a in db.CorporateActions.find({"stockId": info["stockId"]})
                    if any(word in a["purpose"].lower() for word in RESTRUCTURING)]
    for event in inferred_splits(rows, price_events(db, info["stockId"]), restructured):
        db.CorporateActions.insert_one({
            "stockId": info["stockId"], "symbol": symbol, "exDate": event["exDate"],
            "actionType": CONSOLIDATED if event.get("restated") else INFERRED,
            "purpose": event["purpose"], "adjustmentFactor": event["factor"],
            "priceFactor": event["factor"], "updatedAt": now})


def price_events(db, stock_id):
    """The stored actions of a stock that change its price per share, oldest first."""
    stored = db.CorporateActions.find({"stockId": stock_id, "priceFactor": {"$ne": 1.0}})
    events, actions = [], []
    for a in stored:
        if a["actionType"] in INFERRED_TYPES:
            events.append({"exDate": _midnight(a["exDate"].date()), "factor": a["priceFactor"],
                           "purpose": a["purpose"], "restated": a["actionType"] == CONSOLIDATED})
        else:
            actions.append({**a, "exDate": a["exDate"].date().isoformat()})
    return sorted(events + adjustments(actions), key=lambda e: e["exDate"])


def _action_docs(info, actions, now):
    docs = {}
    for action in actions:
        events = adjustments([action])
        docs[(action["exDate"], action["purpose"])] = {
            "stockId": info["stockId"], "symbol": info["symbol"],
            "exDate": _midnight(date.fromisoformat(action["exDate"])),
            "actionType": action["actionType"], "purpose": action["purpose"],
            "adjustmentFactor": float(action["adjustmentFactor"]),
            "priceFactor": events[0]["factor"] if events else 1.0,
            "updatedAt": now,
        }
    return list(docs.values())


def _fetch_actions(info, today):
    """All actions of a stock, including any still filed under its earlier symbols."""
    until = today + LOOK_AHEAD
    actions = nse_mcp.corporate_actions(info["symbol"], nse_mcp.HISTORY_START, until)
    for old in info.get("previousSymbols", []):
        end = old["until"].date()
        if end > nse_mcp.HISTORY_START:
            actions += [a for a in nse_mcp.corporate_actions(old["symbol"], nse_mcp.HISTORY_START, end)
                        if a["exDate"] < end.isoformat()]
    return actions


def reapply(db, stock_id, today):
    """Recompute the adjusted fields of every stored row of a stock."""
    events = price_events(db, stock_id)
    updates = [UpdateOne({"_id": row["_id"]}, {"$set": adjusted_fields(row, events, today)})
               for row in db.StockPriceDaily.find({"stockId": stock_id})]
    if updates:
        db.StockPriceDaily.bulk_write(updates, ordered=False)
    db.StockInfo.update_one({"stockId": stock_id}, {"$set": {"adjustedOn": _midnight(today)}})


def _refresh_one(db, symbol, today):
    info = db.StockInfo.find_one({"symbol": symbol})
    stock_id = info["stockId"]
    events = price_events(db, stock_id)
    checked = info.get("actionsCheckedAt")
    stale = checked is None or (today - checked.date()).days >= REFRESH_DAYS
    applied = info.get("adjustedOn")
    latest = events
    if stale:
        docs = _action_docs(info, _fetch_actions(info, today), datetime.now(timezone.utc))
        # Cleared first, so an interrupted replacement is redone on the next run.
        db.StockInfo.update_one({"stockId": stock_id},
                                {"$unset": {"actionsCheckedAt": "", "adjustedOn": ""}})
        db.CorporateActions.delete_many({"stockId": stock_id, "actionType": {"$nin": INFERRED_TYPES}})
        if docs:
            db.CorporateActions.insert_many(docs)
        # An inferred split gives way to a real action for the same event.
        for doc in docs:
            if doc["priceFactor"] != 1:
                db.CorporateActions.delete_many({"stockId": stock_id, "actionType": {"$in": INFERRED_TYPES}, "exDate": {
                    "$gte": doc["exDate"] - timedelta(days=7), "$lte": doc["exDate"] + timedelta(days=7)}})
        db.StockInfo.update_one({"stockId": stock_id}, {"$set": {"actionsCheckedAt": _midnight(today)}})
        latest = price_events(db, stock_id)
    changed = [(e["exDate"].date(), e["factor"]) for e in events] != \
              [(e["exDate"].date(), e["factor"]) for e in latest]
    # An announced ex-date that has arrived since the rows were last computed.
    due = applied is None or any(applied.date() < e["exDate"].date() <= today for e in latest)
    if changed or due:
        db.StockInfo.update_one({"stockId": stock_id}, {"$unset": {"adjustedOn": ""}})
        reapply(db, stock_id, today)
    elif stale:
        db.StockInfo.update_one({"stockId": stock_id}, {"$set": {"adjustedOn": applied}})


def refresh(db, symbols, today, workers=4):
    """Bring adjustments up to date for these symbols. Returns failure messages."""
    failures = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_refresh_one, db, symbol, today): symbol for symbol in symbols}
        for number, future in enumerate(as_completed(futures), 1):
            try:
                future.result()
            except (nse_mcp.McpError, PyMongoError, KeyError, ValueError, TypeError, AttributeError) as error:
                failures.append(f"{futures[future]} corporate actions: {error}")
            if number % 200 == 0 or number == len(futures):
                print(f"corporate actions {number}/{len(futures)}, {len(failures)} failed", flush=True)
    return failures
