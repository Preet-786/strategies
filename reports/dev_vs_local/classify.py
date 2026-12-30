"""Label every price gap using NSE's daily full bhavcopy, which carries the series. Run after compare.py.

    ../../.env/bin/python classify.py <cache_dir>
"""

import collections
import csv
import io
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pymongo

OUT = Path(__file__).resolve().parent
CACHE = Path(sys.argv[1])
CACHE.mkdir(parents=True, exist_ok=True)
EQUITY = ("EQ", "BE", "BZ")
FILES = ["price_missing_in_local.csv", "price_missing_in_dev.csv"]


def read(name):
    with open(OUT / name, newline="") as f:
        return list(csv.DictReader(f))


def bhavcopy(day):
    path = CACHE / f"{day}.csv"
    if not path.exists():
        stamp = date.fromisoformat(day).strftime("%d%m%Y")
        url = f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{stamp}.csv"
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            path.write_bytes(urllib.request.urlopen(request, timeout=30).read())
        except Exception as error:
            print("no file", day, error)
            return day, None
    if not path.read_bytes().startswith(b"SYMBOL"):  # NSE serves a workbook for some dates
        print("not a CSV", day)
        return day, None
    rows = collections.defaultdict(dict)
    for r in csv.DictReader(io.StringIO(path.read_text()), skipinitialspace=True):
        rows[r["SYMBOL"]][r["SERIES"]] = r
    return day, rows


db = pymongo.MongoClient("mongodb://localhost:12202/?directConnection=true")["stock-data"]
names = {d["symbol"]: [d["symbol"], *[p["symbol"] for p in d.get("previousSymbols", [])]] for d in db.StockInfo.find()}

data = {name: read(name) for name in FILES}
days = sorted({r["date"] for rows in data.values() for r in rows})
with ThreadPoolExecutor(8) as pool:
    bhav = dict(pool.map(bhavcopy, days))

def same_prices(day, r):
    """The equity ticker whose open, high, low, close and previous close all equal this row's."""
    columns = ("OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "PREV_CLOSE")
    want = [float(r[k]) for k in ("open", "high", "low", "close", "prevClose")]
    found = [symbol for symbol, series in day.items() for s in EQUITY
             if s in series and all(abs(float(series[s][c]) - v) < 0.005 for c, v in zip(columns, want))]
    return found[0] if len(found) == 1 else None


for name, rows in data.items():
    for r in rows:
        r["old_symbol"] = ""
        day = bhav[r["date"]]
        if day is None:
            r["bhavcopy"] = "no_file"
            continue
        series = next((day[n] for n in names.get(r["symbol"], [r["symbol"]]) if n in day), {})
        hit = next((series[s] for s in EQUITY if s in series), None)
        if hit:
            same = abs(float(hit["CLOSE_PRICE"]) - float(r["close"])) < 0.005
            r["bhavcopy"] = "equity_close_same" if same else "equity_close_differs"
        elif series:
            r["bhavcopy"] = "other_series:" + "/".join(sorted(series))
        else:
            old = same_prices(day, r)
            r["old_symbol"] = old or ""
            r["bhavcopy"] = "equity_under_old_symbol" if old else "not_in_file"
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows), collections.Counter(r["bhavcopy"] for r in rows).most_common(10))

real = [r for r in data[FILES[0]] if r["bhavcopy"].startswith("equity")]
print("real local gaps: rows", len(real), "symbols", len({r["symbol"] for r in real}))
print(" by reason", collections.Counter(r["reason"] for r in real))
print(" top", collections.Counter(r["symbol"] for r in real).most_common(15))

# Stocks dev has and local lacks altogether: how many of their rows were EQ/BE/BZ.
only = [r["symbol"] for r in read("symbols_only_in_dev.csv")]
stats = {s: [0, "", ""] for s in only}
with ThreadPoolExecutor(8) as pool:
    for day, rows in pool.map(bhavcopy, sorted({*days, *(p.stem for p in CACHE.glob("*.csv"))})):
        for s in only:
            if rows and any(x in rows.get(s, {}) for x in EQUITY):
                st = stats[s]
                st[0] += 1
                st[1] = min(st[1] or day, day)
                st[2] = max(st[2], day)
with open(OUT / "symbols_only_in_dev.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["symbol", "equity_days", "first_equity_day", "last_equity_day"])
    w.writerows(sorted(([s, *v] for s, v in stats.items()), key=lambda r: -r[1]))
last = max(days)
print("dev-only symbols", len(only), "ever equity", sum(v[0] > 0 for v in stats.values()),
      "traded in Dec 2026", sum(v[2] >= "2026-12" for v in stats.values()),
      "days checked", len(days), "of last", last)
print(" top", sorted(((s, v[0], v[2]) for s, v in stats.items()), key=lambda x: -x[1])[:10])
