"""Snapshot all NSE stocks from the live MCP server every 30 minutes and report at 16:00 IST.

    ../../.env/bin/python monitor.py

Writes runs.json, requests.csv, snapshots/<HHMM>.csv and REPORT.md under <today>/.
"""

import collections
import csv
import json
import string
import subprocess
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pymongo

LIVE = "https://mcp.nseindia.in/cmmkt/mcp"
HISTORY = "https://mcp.nseindia.in/bhavcopy/cm/mcp"
NOW = datetime.now()  # machine clock is IST
OUT = Path(__file__).resolve().parent / f"{NOW:%Y-%m-%d}"
MARKET_OPEN = NOW.replace(hour=9, minute=15, second=0, microsecond=0)
MARKET_CLOSE = NOW.replace(hour=15, minute=30, second=0, microsecond=0)
REPORT_AT = NOW.replace(hour=16, minute=0, second=0, microsecond=0)
MAX_AGE = timedelta(minutes=5)  # NSE states a 1-3 minute delay
FIELDS = ["symbol", "series", "lastTradedPrice", "openPrice", "highPrice", "lowPrice",
          "preClosePrice", "volume", "latestTimestamp"]

requests_log = []


def call(url, method, params, label):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "User-Agent": "mcp-client/1.0"}
    for attempt in (1, 2):
        started, error, result = time.time(), "", None
        at = datetime.now()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=60) as r:
                payload = json.load(r)
            if "error" in payload or payload["result"].get("isError"):
                error = json.dumps(payload.get("error") or payload["result"])[:200]
            else:
                result = payload["result"]
        except Exception as e:
            error = f"{type(e).__name__}: {e}"[:200]
        requests_log.append([at.isoformat(timespec="seconds"), url, label, attempt,
                             round(time.time() - started, 3), "ok" if not error else "fail", error])
        if result is not None:
            return result
        time.sleep(3)
    return None


def tool(name, arguments, label):
    result = call(LIVE, "tools/call", {"name": name, "arguments": arguments}, label)
    if result is None:
        return None
    try:
        return json.loads(result["content"][0]["text"])
    except (ValueError, KeyError, IndexError) as e:
        requests_log[-1][5:] = ["fail", f"bad payload: {e}"]
        return None


def snapshot(bz_symbols):
    started = datetime.now()
    up = {name: call(url, "tools/list", {}, "health") is not None
          for name, url in (("live", LIVE), ("historical", HISTORY))}
    stocks, failed, capped = {}, [], []
    for prefix in string.ascii_uppercase + string.digits:
        data = tool("cm_get_equity_stocks", {"limit": 500, "symbolFilter": prefix}, f"prefix {prefix}")
        if data is None:
            failed.append(prefix)
            continue
        if len(data["stocks"]) >= 500:
            capped.append(prefix)
        for s in data["stocks"]:
            stocks[(s["symbol"], s["series"])] = (s, datetime.now())
    bz_missing = []
    for symbol in bz_symbols:
        if any(k[0] == symbol for k in stocks):
            continue
        data = tool("cm_get_stock_quote", {"symbol": symbol}, f"quote {symbol}")
        if data and data.get("stock"):
            stocks[(symbol, data["stock"]["series"])] = (data["stock"], datetime.now())
        else:
            bz_missing.append(symbol)

    stale, ages = [], []
    OUT.joinpath("snapshots").mkdir(parents=True, exist_ok=True)
    with open(OUT / "snapshots" / f"{started:%H%M}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS + ["fetched_at", "stale"])
        for stock, fetched in stocks.values():
            try:
                stamp = datetime.strptime(stock["latestTimestamp"], "%Y-%m-%d %H:%M:%S")
            except (KeyError, TypeError, ValueError):
                stamp = None
            # While the market is open the price must be minutes old; afterwards, from the close.
            oldest_ok = min(fetched, MARKET_CLOSE) - MAX_AGE
            is_stale = stamp is None or stamp < oldest_ok
            if stamp:
                ages.append(max(0, (min(fetched, MARKET_CLOSE) - stamp).total_seconds()))
            if is_stale:
                stale.append((stock["symbol"], stock.get("latestTimestamp")))
            w.writerow([stock.get(k) for k in FIELDS] + [fetched.isoformat(timespec="seconds"), int(is_stale)])
    ages.sort()
    return {
        "started": started.isoformat(timespec="seconds"),
        "seconds": round((datetime.now() - started).total_seconds()),
        "live_up": up["live"], "historical_up": up["historical"],
        "stocks": len(stocks), "series": dict(collections.Counter(k[1] for k in stocks)),
        "stale": len(stale), "stale_examples": stale[:10],
        "median_age_s": round(ages[len(ages) // 2]) if ages else None,
        "max_age_s": round(ages[-1]) if ages else None,
        "failed_prefixes": failed, "capped_prefixes": capped, "bz_missing": bz_missing,
        "symbols": sorted(k[0] for k in stocks),
    }


def report(runs, slots):
    total = len(requests_log)
    fails = [r for r in requests_log if r[5] == "fail"]
    times = sorted(r[4] for r in requests_log if r[5] == "ok")
    pct = lambda p: times[min(len(times) - 1, int(len(times) * p))] if times else "-"
    everything = set().union(*(set(r["symbols"]) for r in runs))
    lines = [
        f"# NSE MCP live server monitor, {NOW:%d %b %Y}", "",
        f"Runs: {len(runs)} of {len(slots)} planned, {runs[0]['started'][11:16]} to {runs[-1]['started'][11:16]} IST. "
        "The server was checked only during these runs.", "",
        "## Availability", "",
        f"- Requests: {total}, failed: {len(fails)} ({100 * (total - len(fails)) / total:.2f}% succeeded, retries counted)",
        f"- Live server answered the health check in {sum(r['live_up'] for r in runs)} of {len(runs)} runs; "
        f"historical server in {sum(r['historical_up'] for r in runs)}",
        f"- Response time (successful): median {pct(0.5)} s, 95th percentile {pct(0.95)} s, slowest {pct(1)} s", "",
        "## Coverage and freshness", "",
        f"A price is stale if its timestamp is over {MAX_AGE.seconds // 60} minutes before the fetch "
        "(after 15:30, before the close). Age is measured the same way.", "",
        "| Run | Stocks | Stale | Median age (s) | Oldest (s) | Took (s) | Failed prefixes |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in runs:
        lines.append(f"| {r['started'][11:16]} | {r['stocks']} | {r['stale']} | {r['median_age_s']} | {r['max_age_s']} "
                     f"| {r['seconds']} | {' '.join(r['failed_prefixes']) or '-'} |")
    lines += ["", f"Distinct symbols seen: {len(everything)}. Not present in every run: "
              f"{sum(any(s not in set(r['symbols']) for r in runs) for s in everything)}."]
    capped = sorted({p for r in runs for p in r["capped_prefixes"]})
    lines.append(f"Prefixes that hit the 500 cap (rows cut off): {', '.join(capped) or 'none'}.")
    lines.append(f"BZ symbols never returned: {', '.join(sorted(set.intersection(*(set(r['bz_missing']) for r in runs)))) or 'none'}.")
    lines += ["", "## Stale examples (last run)", ""]
    lines += [f"- {s}: {t}" for s, t in runs[-1]["stale_examples"]] or ["None."]
    if fails:
        lines += ["", "## Errors", ""]
        lines += [f"- {n} x {e}" for e, n in collections.Counter(r[6] for r in fails).most_common(10)]
    (OUT / "REPORT.md").write_text("\n".join(lines) + "\n")
    return f"{len(runs)}/{len(slots)} runs, {len(fails)}/{total} requests failed, last run {runs[-1]['stale']} stale"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    db = pymongo.MongoClient("mongodb://localhost:12202/?directConnection=true", serverSelectionTimeoutMS=5000)["stock-data"]
    bz_symbols = [x["symbol"] for x in db.StockInfo.find({"series": "BZ", "isActive": True})]

    slots = [NOW]
    slot = NOW.replace(minute=0, second=0, microsecond=0)
    while slot < REPORT_AT:
        slot += timedelta(minutes=30)
        if slot > NOW:
            slots.append(slot)

    runs = []
    for slot in slots:
        # Short sleeps against the wall clock, so a suspended machine does not shift the schedule.
        while datetime.now() < slot:
            time.sleep(min(30, max(1, (slot - datetime.now()).total_seconds())))
        if datetime.now() - slot > timedelta(minutes=15) and slot != slots[-1]:
            print("missed slot", slot, flush=True)
            continue
        runs.append(snapshot(bz_symbols))
        (OUT / "runs.json").write_text(json.dumps(runs))
        with open(OUT / "requests.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["at", "url", "label", "attempt", "seconds", "status", "error"])
            w.writerows(requests_log)
        r = runs[-1]
        print(r["started"], "stocks", r["stocks"], "stale", r["stale"], "failed", r["failed_prefixes"], flush=True)

    summary = report(runs, slots)
    print("report written:", summary, flush=True)
    subprocess.run(["notify-send", "-u", "critical", "NSE MCP monitor report ready", f"{summary}\n{OUT / 'REPORT.md'}"])


if __name__ == "__main__":
    main()
