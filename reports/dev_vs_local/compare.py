"""Compare dev stock data with the local NSE MCP copy. Reads only; writes CSVs next to this file.

    DEV_URI='mongodb://...' ../../.env/bin/python compare.py
"""

import collections
import csv
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pymongo

OUT = Path(__file__).resolve().parent
LOCAL_URI = "mongodb://localhost:12202/?directConnection=true"
EQUITY = {"EQ", "BE", "BZ"}
FIELDS = [("open", "open"), ("high", "high"), ("low", "low"), ("close", "close"), ("prevClose", "prev_close")]
TOL = 0.005
EPOCH = date(1970, 1, 1)

dev = pymongo.MongoClient(os.environ["DEV_URI"])["cusp-money-public-data"]
loc = pymongo.MongoClient(LOCAL_URI)["stock-data"]


def day_of(ts):
    return EPOCH + timedelta(days=ts // 86400)


def write(name, header, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


local_info = {d["symbol"]: d for d in loc.StockInfo.find()}
sid_to_symbol = {d["stockId"]: s for s, d in local_info.items()}
start = loc.StockPriceDaily.find_one(sort=[("date", 1)])["date"].date()
local_end = loc.StockPriceDaily.find_one(sort=[("date", -1)])["date"].date()
dev_end = day_of(dev.StockPrice.find_one({"stock_exchange": "NSE"}, sort=[("date", -1)])["date"])
end = min(local_end, dev_end)
print("range", start, end)

# Old names of renamed stocks point at the current symbol, unless the old name is in use again.
alias = {s: s for s in local_info}
for s, d in local_info.items():
    for p in d.get("previousSymbols", []):
        alias.setdefault(p["symbol"], s)

infos = list(dev.StockInfo.find({"stock_exchange": "NSE"}))
isin_map, id_map, dev_equity = {}, {}, set()
# Equity series last, so they win when an ISIN or id is shared with another series.
for x in sorted(infos, key=lambda x: x.get("series") in EQUITY):
    name = x.get("tracker_symbol")
    if x.get("series") in EQUITY:
        dev_equity.add(alias.get(name, name))
    elif name in alias:
        continue  # e.g. partly paid shares listed under the same symbol
    symbol = alias.get(name, name)
    if x.get("isin_code"):
        isin_map[x["isin_code"]] = symbol
    id_map[x.get("instrument_id")] = symbol

dev_rows = collections.defaultdict(list)
unmapped = collections.Counter()
non_equity = []
lo = (start - EPOCH).days * 86400
hi = (end - EPOCH).days * 86400 + 86399
projection = {"_id": 0, "date": 1, "isin_code": 1, "instrument_id": 1, **{f: 1 for _, f in FIELDS}}
for r in dev.StockPrice.find({"stock_exchange": "NSE", "date": {"$gte": lo, "$lte": hi}}, projection).batch_size(20000):
    symbol = isin_map.get(r.get("isin_code")) or id_map.get(r.get("instrument_id"))
    if symbol is None:
        unmapped[(r.get("isin_code"), r.get("instrument_id"))] += 1
        continue
    isin = r.get("isin_code") or ""
    if isin.startswith("INE") and isin[7:9] != "01":  # debentures, preference shares etc.
        non_equity.append([symbol, day_of(r["date"]), isin, *[r.get(f) for _, f in FIELDS]])
        continue
    if r.get("isin_code"):
        isin_map.setdefault(r["isin_code"], symbol)
    dev_rows[(symbol, day_of(r["date"]))].append(tuple(r.get(f) for _, f in FIELDS) + (r.get("isin_code"),))
print("dev keys", len(dev_rows), "unmapped rows", sum(unmapped.values()))

local_rows = {}
q = {"date": {"$gte": datetime.combine(start, datetime.min.time()), "$lte": datetime.combine(end, datetime.min.time())}}
for r in loc.StockPriceDaily.find(q).batch_size(20000):
    local_rows[(sid_to_symbol[r["stockId"]], r["date"].date())] = (tuple(r.get(f) for f, _ in FIELDS), r["series"])
print("local keys", len(local_rows))

dev_days = {d for _, d in dev_rows}
local_days = {d for _, d in local_rows}
write("trading_days_missing.csv", ["date", "missing_in", "rows_on_other_side"],
      [[d, "local", sum(k[1] == d for k in dev_rows)] for d in sorted(dev_days - local_days)]
      + [[d, "dev", sum(k[1] == d for k in local_rows)] for d in sorted(local_days - dev_days)])

missing_dev, missing_local, mismatch, dups = [], [], [], []
matched = 0
field_counts = collections.Counter()
for key, (values, series) in local_rows.items():
    candidates = dev_rows.get(key)
    if not candidates:
        missing_dev.append([key[0], key[1], series, *values])
        continue

    def differing(c):
        return [
            (name, a, c[i]) for i, ((name, _), a) in enumerate(zip(FIELDS, values))
            if a is None or c[i] is None or abs(a - c[i]) > TOL
        ]

    best = min(candidates, key=lambda c: len(differing(c)))
    diff = differing(best)
    if not diff:
        matched += 1
        continue
    names = [n for n, _, _ in diff]
    field_counts.update(names)
    pct = max((abs(a - b) / b * 100 for _, a, b in diff if a is not None and b), default="")
    mismatch.append([key[0], key[1], series, best[-1], "|".join(names), round(pct, 3) if pct != "" else "",
                     *[v for pair in zip(values, best[:5]) for v in pair]])

for key, candidates in dev_rows.items():
    symbol, d = key
    if len({c[:5] for c in candidates}) > 1:
        dups.extend([symbol, d, c[-1], *c[:5]] for c in candidates)
    if symbol in local_info and key not in local_rows:
        first = local_info[symbol].get("firstDate")
        reason = "before_local_history" if first and d < first.date() else "gap"
        missing_local.append([symbol, d, reason, candidates[0][-1], *candidates[0][:5]])

price_names = [n for n, _ in FIELDS]
write("dev_non_equity_rows.csv", ["symbol", "date", "isin", *price_names], sorted(non_equity))
write("price_missing_in_dev.csv", ["symbol", "date", "series", *price_names], sorted(missing_dev))
write("price_missing_in_local.csv", ["symbol", "date", "reason", "dev_isin", *price_names], sorted(missing_local))
write("price_mismatch.csv", ["symbol", "date", "series", "dev_isin", "fields", "max_diff_pct",
                             *[f"{n}_{side}" for n in price_names for side in ("local", "dev")]], sorted(mismatch))
write("dev_conflicting_duplicates.csv", ["symbol", "date", "isin", *price_names], sorted(dups))

dev_counts = collections.Counter(s for s, _ in dev_rows)
local_counts = collections.Counter(s for s, _ in local_rows)
write("symbols_only_in_dev.csv", ["symbol", "dev_price_rows"],
      sorted([s, n] for s, n in dev_counts.items() if s in dev_equity and s not in local_info))
write("symbols_only_in_local.csv", ["symbol", "local_price_rows"],
      sorted([s, n] for s, n in local_counts.items() if s not in dev_counts))

per = collections.defaultdict(collections.Counter)
for label, rows in [("missing_in_dev", missing_dev), ("missing_in_local", missing_local), ("mismatch", mismatch)]:
    for r in rows:
        per[r[0]][label] += 1
cols = ["missing_in_dev", "missing_in_local", "mismatch"]
write("summary_by_symbol.csv", ["symbol", "local_rows", "dev_rows", *cols],
      sorted(([s, local_counts[s], dev_counts[s], *[c[k] for k in cols]] for s, c in per.items()),
             key=lambda r: -sum(r[3:])))


# Corporate actions: one entry per (symbol, ex date, type), value = price factor or dividend per share.
def local_actions():
    out = collections.defaultdict(list)
    for a in loc.CorporateActions.find():
        symbol, d, text = sid_to_symbol.get(a["stockId"]), a["exDate"].date(), a["purpose"]
        if symbol is None or not start <= d <= end:
            continue
        kind = a["actionType"].replace("INFERRED_", "")
        if kind in ("SPLIT", "BONUS", "CONSOLIDATION"):
            out[(symbol, d, "SPLIT" if kind == "CONSOLIDATION" else kind)].append((a["adjustmentFactor"], text))
        if re.search(r"\brights\b", text, re.I):
            out[(symbol, d, "RIGHTS")].append((None, text))
        if re.search(r"dividend|\bdiv\b", text, re.I):
            amounts = [float(m) for part in text.split("/") if re.search(r"div", part, re.I)
                       for m in re.findall(r"R[se]\.?\s*(\d+(?:\.\d+)?)", part)]
            if amounts:
                out[(symbol, d, "DIVIDEND")].append((sum(amounts), text))
    return out


def dev_actions():
    out = collections.defaultdict(dict)
    span = {"exchange_code": 1, "execution_date": {"$gte": lo, "$lte": hi}}
    for a in dev.EquityCorporateAction.find(span):
        symbol = isin_map.get(a.get("isin"))
        if symbol not in local_info:
            continue
        kind = a["corporate_action"]["record_type"]
        rec = next(iter(a["corporate_action"]["record"].values()), {})
        d, sig = day_of(a["execution_date"]), a["action_signature"]
        value = None
        if kind == "StockSplit" and rec.get("split_from"):
            name, value = "SPLIT", rec.get("split_to", 0) / rec["split_from"]
        elif kind == "BonusIssue" and rec.get("per_n_share"):
            name, value = "BONUS", rec["per_n_share"] / (rec["per_n_share"] + rec.get("additional_share", 0))
        elif kind == "RightsIssue":
            name = "RIGHTS"
        elif kind == "StockDividend" and rec.get("dividend_amount"):
            name, value = "DIVIDEND", rec["dividend_amount"]
        else:
            continue
        out[(symbol, d, name)][sig] = (value, a.get("raw_subject", ""))
    return {k: list(v.values()) for k, v in out.items()}


def total(kind, entries):
    values = [v for v, _ in entries if v is not None]
    if not values:
        return None
    if kind == "DIVIDEND":
        return round(sum(values), 4)
    product = 1.0
    for v in set(round(v, 4) for v in values):
        product *= v
    return round(product, 4)


la, da = local_actions(), dev_actions()
ca_rows = []
ca_matched = collections.Counter()
used = set()
for key in sorted(la):
    symbol, d, kind = key
    a = total(kind, la[key])
    text = " ; ".join(t for _, t in la[key])
    if key in da:
        b = total(kind, da[key])
        if a is None or b is None or abs(a - b) <= 0.001:
            ca_matched[kind] += 1
        else:
            ca_rows.append(["value_mismatch", symbol, kind, d, d, a, b, text, " ; ".join(t for _, t in da[key])])
        continue
    near = sorted((abs((o - d).days), o) for s, o, k in da
                  if s == symbol and k == kind and (s, o, k) not in la and (s, o, k) not in used
                  and abs((o - d).days) <= 7)
    if near:
        o = near[0][1]
        used.add((symbol, o, kind))
        ca_rows.append(["date_mismatch", symbol, kind, d, o, a, total(kind, da[(symbol, o, kind)]), text,
                        " ; ".join(t for _, t in da[(symbol, o, kind)])])
    else:
        isins = [i for i, s in isin_map.items() if s == symbol]
        ts = (d - EPOCH).days * 86400
        bse = dev.EquityCorporateAction.find_one(
            {"isin": {"$in": isins}, "exchange_code": 2, "execution_date": {"$gte": ts, "$lte": ts + 86399}})
        status = "only_under_bse_in_dev" if bse else "missing_in_dev"
        ca_rows.append([status, symbol, kind, d, "", a, "", text, bse.get("raw_subject", "") if bse else ""])
for key in sorted(da):
    if key not in la and key not in used:
        symbol, d, kind = key
        ca_rows.append(["missing_in_local", symbol, kind, "", d, "", total(kind, da[key]), "",
                        " ; ".join(t for _, t in da[key])])
write("corporate_actions_diff.csv", ["status", "symbol", "type", "ex_date_local", "ex_date_dev",
                                     "value_local", "value_dev", "text_local", "text_dev"], ca_rows)

print("price matched", matched, "mismatch", len(mismatch), "by field", dict(field_counts))
print("missing_in_local by reason", collections.Counter(r[2] for r in missing_local))
print("CA matched", dict(ca_matched))
print("CA diff", sorted(collections.Counter((r[2], r[0]) for r in ca_rows).items()))
