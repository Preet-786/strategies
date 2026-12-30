"""Writes made by the fetch commands."""
from datetime import date, datetime, timezone

from bson import ObjectId

from pymongo import UpdateOne

from data_fetch.stock_data.adjust import adjusted_fields, price_events
from data_fetch.stock_data.symbol_changes import previous


def _now():
    return datetime.now(timezone.utc)


def upsert_prices(db, docs):
    """Insert or update by stock and date. Null values never replace stored ones.

    Each doc's symbol must already be in StockInfo.
    """
    if not docs:
        return
    now = _now()
    symbols = list({d["symbol"] for d in docs})
    ids = {i["symbol"]: i["stockId"] for i in db.StockInfo.find({"symbol": {"$in": symbols}})}
    events = {symbol: price_events(db, stock_id) for symbol, stock_id in ids.items()}
    # date.today(), not UTC: the same calendar the adjustments use
    docs = [{**d, "stockId": ids[d["symbol"]], **adjusted_fields(d, events[d["symbol"]], date.today())}
            for d in docs]
    db.StockPriceDaily.bulk_write([
        UpdateOne(
            {"stockId": d["stockId"], "date": d["date"]},
            {"$set": {**{k: v for k, v in d.items() if v is not None}, "updatedAt": now}},
            upsert=True)
        for d in docs], ordered=False)
    spans = {}
    for d in docs:
        first, last = spans.get(d["stockId"], (d["date"], d["date"]))
        spans[d["stockId"]] = (min(first, d["date"]), max(last, d["date"]))
    db.StockInfo.bulk_write([
        UpdateOne({"stockId": stock_id}, {"$min": {"firstDate": first}, "$max": {"lastDate": last}})
        for stock_id, (first, last) in spans.items()], ordered=False)


def _rename(db, stock_id, symbol, now):
    """A renamed stock keeps its id; every collection takes the new symbol."""
    for collection in (db.StockPriceDaily, db.CorporateActions):
        collection.update_many({"stockId": stock_id}, {"$set": {"symbol": symbol}})
    db.StockInfo.update_one({"stockId": stock_id}, {"$set": {"symbol": symbol, "updatedAt": now}})


def update_symbols(db, symbols, changes=()):
    """Record the current symbol list; stocks missing from it become inactive."""
    if not symbols:
        raise ValueError("symbol list is empty")
    now = _now()
    known = {i["symbol"]: i["stockId"] for i in db.StockInfo.find()}
    for symbol in symbols:
        earlier = previous(symbol, changes)
        if symbol not in known:
            old = next((p["symbol"] for p in earlier if p["symbol"] in known and p["symbol"] not in symbols), None)
            if old:
                _rename(db, known.pop(old), symbol, now)
        db.StockInfo.update_one(
            {"symbol": symbol},
            {"$set": {"series": symbols[symbol]["series"], "isActive": True,
                      "previousSymbols": earlier, "updatedAt": now},
             "$setOnInsert": {"stockId": ObjectId()}},
            upsert=True)
    db.StockInfo.update_many({"symbol": {"$nin": list(symbols)}, "isActive": True},
                             {"$set": {"isActive": False, "updatedAt": now}})


def loaded_symbols(db):
    return {d["symbol"] for d in db.StockInfo.find({"historyLoadedAt": {"$exists": True}})}


def actions_checked(db, symbol):
    return db.StockInfo.find_one({"symbol": symbol, "actionsCheckedAt": {"$exists": True}}) is not None


def mark_loaded(db, symbol):
    db.StockInfo.update_one({"symbol": symbol}, {"$set": {"historyLoadedAt": _now()}})
