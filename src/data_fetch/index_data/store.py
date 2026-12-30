"""Write snapshot rows to IndexPrice, matched to IndexInfo."""
from datetime import datetime, timezone

from pymongo import UpdateOne

from data_fetch.index_data.snapshot import name_key

PRICE_RETURN = 1  # index_type; 2 is total return, which the snapshot does not carry
TRADED = ("volume", "turnover")
VALUES = ("open", "high", "low", "close", "pe", "pb", "div_yield", *TRADED)
IGNORED = {name_key("Nifty Mahindra Group")}  # a different series under a similar name
# Names the older files use, by the name the index has now.
OLD_NAMES = {
    "NIFTY 50": ["CNX Nifty", "S&P CNX Nifty"],
    "NIFTY 500": ["CNX 500", "S&P CNX 500"],
    "NIFTY 500 Shariah": ["CNX 500 Shariah", "S&P CNX 500 Shariah"],
    "NIFTY 50 Shariah": ["CNX Nifty Shariah", "S&P CNX Nifty Shariah"],
    "NIFTY 50 Dividend Points": ["CNX Nifty Dividend", "S&P CNX Nifty Dividend"],
    "NIFTY Next 50": ["CNX Nifty Junior"],
    "NIFTY 100": ["CNX 100"],
    "NIFTY 100 Equal Weight": ["CNX 100 Equal Weight"],
    "NIFTY 200": ["CNX 200"],
    "NIFTY Alpha 50": ["CNX Alpha Index"],
    "NIFTY Auto": ["CNX Auto"],
    "NIFTY Bank": ["CNX Bank"],
    "NIFTY Commodities": ["CNX Commodities"],
    "NIFTY India Consumption": ["CNX Consumption"],
    "NIFTY 50 USD": ["CNX DEFTY"],
    "NIFTY Dividend Opportunities 50": ["CNX Dividend Opportunities"],
    "NIFTY Energy": ["CNX Energy"],
    "NIFTY FMCG": ["CNX FMCG"],
    "NIFTY Financial Services": ["CNX Finance"],
    "NIFTY High Beta 50": ["CNX High Beta"],
    "NIFTY IT": ["CNX IT"],
    "NIFTY Infrastructure": ["CNX Infrastructure"],
    "NIFTY Low Volatility 50": ["CNX Low Volatility"],
    "NIFTY MNC": ["CNX MNC"],
    "NIFTY Media": ["CNX Media"],
    "NIFTY Metal": ["CNX Metal"],
    "NIFTY Midcap 100": ["CNX Midcap", "Nifty Free Float Midcap 100"],
    "NIFTY PSE": ["CNX PSE"],
    "NIFTY PSU Bank": ["CNX PSU Bank"],
    "NIFTY Pharma": ["CNX Pharma"],
    "NIFTY Realty": ["CNX Realty"],
    "NIFTY Services Sector": ["CNX Service Sector"],
    "NIFTY Shariah 25": ["CNX Shariah25"],
    "NIFTY Smallcap 100": ["CNX Smallcap", "Nifty Free Float Smallcap 100"],
    "NIFTY 100 Liquid 15": ["LIX 15"],
    "NIFTY Midcap Liquid 15": ["LIX15 Midcap"],
    "NIFTY Growth Sectors 15": ["NI15"],
    "NIFTY 50 Value 20": ["NV 20"],
    "NIFTY 100 Quality 30": ["Nifty Quality 30"],
}
RENAMED = {name_key(o): name_key(new) for new, olds in OLD_NAMES.items() for o in olds}


def _indices(db):
    """{name key: IndexInfo document}; None where a key fits more than one index."""
    found = {}
    for info in db.IndexInfo.find({"index_type": PRICE_RETURN}):
        names = [info["index_display_name"]]
        names += [n[field] for n in info["index_names"] for field in ("index_name", "short_name")]
        for key in {name_key(name) for name in names} - {""}:
            found[key] = None if key in found else info
    return found


def save(db, day, rows, only=None):
    """Add or update one day's rows. Returns (rows written, names not in IndexInfo).

    With `only`, just those fields are set, on rows already stored.
    """
    record_date = int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())
    now = int(datetime.now(timezone.utc).timestamp())
    indices, unknown, matched = _indices(db), [], {}
    for row in rows:
        key = name_key(row["name"])
        if key in IGNORED:
            continue
        info = indices.get(RENAMED.get(key, key))
        if info is None:
            unknown.append(row["name"])
        else:
            matched[info["index_id"]] = (info, row, key in RENAMED)

    updates = []
    for index_id, (info, row, renamed) in matched.items():
        stored = db.IndexPrice.find_one({"index_id": index_id, "record_date": record_date}) or {}
        # An old name is trusted only where the stored close agrees.
        if renamed and stored and abs(stored.get("close", 0) - row["close"]) > 0.01:
            continue
        changes = {k: row[k] for k in only or VALUES if row[k] is not None and row[k] != stored.get(k)}
        if not changes or (only and not stored):
            continue
        # Keep the names the index's earlier rows are stored under.
        last = db.IndexPrice.find_one({"index_id": index_id}, sort=[("record_date", -1)])
        names = last or info["index_names"][0]
        updates.append(UpdateOne(
            {"index_id": index_id, "record_date": record_date},
            {"$set": {**changes, "updated_at": now},
             "$setOnInsert": {"index_name": names["index_name"], "short_name": names["short_name"],
                              "index_type": PRICE_RETURN, "created_at": now}},
            upsert=only is None))
    if updates:
        db.IndexPrice.bulk_write(updates, ordered=False)
    return len(updates), unknown
