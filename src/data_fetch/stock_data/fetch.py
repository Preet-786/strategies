"""Load NSE equity prices into MongoDB.

historical: each symbol's full history. daily: one trading day for all symbols.
fill-gaps: add days the MCP server lacks from NSE's daily files.
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bson.int64 import Int64
from pymongo.errors import PyMongoError

from data_fetch import index_constituents
from data_fetch.stock_data import adjust, bhavcopy, nse_mcp, store, symbol_changes
from utils import mongo

WORKERS = 4
BATCH = 50
FAILURES = (nse_mcp.McpError, PyMongoError, OSError, KeyError, ValueError, TypeError)


def price_doc(symbol, series, day, open_, high, low, close, prev_close, volume, turnover):
    return {
        "symbol": symbol, "series": series,
        "date": datetime.fromisoformat(day).replace(tzinfo=timezone.utc),
        "open": float(open_), "high": float(high), "low": float(low), "close": float(close),
        "prevClose": float(prev_close), "volume": Int64(volume),
        "turnover": None if turnover is None else float(turnover),
    }


def bar_docs(symbol, bars):
    return [price_doc(symbol, b["series"], b["date"], b["open"], b["high"], b["low"], b["close"],
                      b["prevClose"], b["volume"], b.get("totalTradedValue"))
            for b in bars if b["series"] in nse_mcp.SERIES]


def symbol_history(symbol, since, today, previous=()):
    """All bars from `since` to `today` in 3 month windows, including earlier symbols.

    Rows are returned under `symbol`, whatever it was called at the time.
    """
    docs = {}
    names = [{"symbol": symbol, "from": None, "until": None}, *previous]
    for name in names:
        first = max(since, name["from"].date()) if name["from"] else since
        end = min(today, name["until"].date() - timedelta(days=1)) if name["until"] else today
        last = end
        while end >= first:
            bars = nse_mcp.history(name["symbol"], end)
            for doc in bar_docs(name["symbol"], bars):
                if first <= doc["date"].date() <= last:
                    docs.setdefault(doc["date"], {**doc, "symbol": symbol})
            # Continue from the earliest date actually returned: the server sometimes serves
            # less than the 3 months asked for, and the rest must not be skipped.
            # Dates after `end` are ignored, so that every step moves back in time.
            earliest = min((d for d in (date.fromisoformat(b["date"]) for b in bars) if d <= end),
                           default=None)
            end = (earliest or nse_mcp.months_back(end, 3)) - timedelta(days=1)
    return list(docs.values())


def run_each(symbols, work):
    """Run work(symbol) in parallel. Returns (results by symbol, failure messages)."""
    results, failures = {}, []
    pool = ThreadPoolExecutor(max_workers=WORKERS)
    try:
        futures = {pool.submit(work, symbol): symbol for symbol in symbols}
        for number, future in enumerate(as_completed(futures), 1):
            symbol = futures[future]
            try:
                results[symbol] = future.result()
            except FAILURES as error:
                failures.append(f"{symbol}: {error}")
            if number % 100 == 0 or number == len(futures):
                print(f"{number}/{len(futures)} symbols, {len(failures)} failed", flush=True)
    finally:
        pool.shutdown(cancel_futures=True)
    return results, failures


def historical(db, symbols, since, reload):
    pending = sorted(symbols if reload else set(symbols) - store.loaded_symbols(db))
    print(f"Loading history for {len(pending)} symbols from {since}")

    def load(symbol):
        previous = db.StockInfo.find_one({"symbol": symbol}).get("previousSymbols", [])
        docs = symbol_history(symbol, since, date.today(), previous)
        adjust.store_inferred_splits(db, symbol, docs)
        store.upsert_prices(db, docs)
        # A shortened load must not count as the full history.
        # Nor does one with no prices, or whose adjustments are still unknown.
        if since <= nse_mcp.HISTORY_START and docs and store.actions_checked(db, symbol):
            store.mark_loaded(db, symbol)
        return len(docs)

    results, failures = run_each(pending, load)
    print(f"Stored {sum(results.values())} prices for {len(results)} symbols")
    return failures


def bars_on(symbol, day):
    return [d for d in bar_docs(symbol, nse_mcp.history(symbol, day)) if d["date"].date() == day]


def daily_latest(db, symbols, live):
    """The bulk quote does not say which series it came from, and is sometimes a block deal
    or same-day settlement row. A quote is used as it is only when its date and volume match
    the live feed's equity row; otherwise history, which names the series, supplies it."""
    stored, missing, doubtful, failures = 0, [], {}, []
    names = sorted(symbols)
    for start in range(0, len(names), BATCH):
        batch = names[start:start + BATCH]
        try:
            docs = []
            for quote in nse_mcp.quotes(batch):
                symbol = quote["symbol"]
                if "error" in quote:
                    missing.append(symbol)
                    continue
                info = live[symbol]
                # BZ stocks are not in the live feed, so history always supplies them.
                if not (info.get("latestTimestamp", "").startswith(quote["date"])
                        and info.get("volume") == quote["volume"]):
                    doubtful[symbol] = date.fromisoformat(quote["date"])
                    continue
                docs.append(price_doc(
                    symbol, info["series"], quote["date"], quote["open"], quote["high"],
                    quote["low"], quote["close"], quote["prev_close"], quote["volume"],
                    round(info["value"] * 1e7, 2)))  # the live feed gives turnover in crore
            store.upsert_prices(db, docs)
            stored += len(docs)
        except FAILURES as error:
            failures.append(f"{batch[0]}..{batch[-1]}: {error}")

    def confirm(symbol):
        docs = bars_on(symbol, doubtful[symbol])
        store.upsert_prices(db, docs)
        return len(docs)

    skipped = []
    if doubtful:
        print(f"Checking {len(doubtful)} quotes against history")
        results, errors = run_each(sorted(doubtful), confirm)
        failures += errors
        stored += sum(results.values())
        skipped = sorted(symbol for symbol, count in results.items() if not count)
    print(f"Stored {stored} prices")
    if missing:
        print(f"No quote for {len(missing)} symbols: {', '.join(missing[:20])}")
    if skipped:
        print(f"No EQ/BE row on the server for {len(skipped)} symbols: {', '.join(skipped[:20])}")
    return failures


def daily_on(db, symbols, day):
    """A past date: the server has no all-symbol quote for it, so ask symbol by symbol."""
    def load(symbol):
        docs = bars_on(symbol, day)
        store.upsert_prices(db, docs)
        return len(docs)

    results, failures = run_each(sorted(symbols), load)
    stored = sum(results.values())
    print(f"Stored {stored} prices for {day}" + ("" if stored else " (holiday or no data)"))
    return failures


def fill_gaps(db):
    last = db.StockPriceDaily.find_one(sort=[("date", -1)])
    if last is None:
        print("No prices stored; run historical first", file=sys.stderr)
        return 1
    mongo.apply_schema(db)
    added, failures = bhavcopy.fill(db, nse_mcp.HISTORY_FIRST_DAY, last["date"].date())
    print(f"Added {sum(added.values())} rows for {len(added)} symbols")
    return report(failures)


def report(failures):
    for failure in failures[:50]:
        print(f"Failed {failure}", file=sys.stderr)
    if failures:
        print(f"{len(failures)} failures; run the command again to retry them", file=sys.stderr)
    return 1 if failures else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m data_fetch.stock_data", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    history_args = commands.add_parser("historical", help="full history, symbol by symbol")
    history_args.add_argument("--since", type=date.fromisoformat, default=nse_mcp.HISTORY_START)
    history_args.add_argument("--reload", action="store_true", help="also reload symbols already loaded")
    daily_args = commands.add_parser("daily", help="latest trading day, or --date")
    daily_args.add_argument("--date", type=date.fromisoformat)
    commands.add_parser("fill-gaps", help="add missing days from NSE's bhavcopy files")
    for sub in (history_args, daily_args):
        sub.add_argument("--symbols", help="comma separated (default: all)")
    args = parser.parse_args(argv)

    db = mongo.connect()
    with db.client:
        return run_command(db, args, datetime.now(ZoneInfo("Asia/Kolkata")).date())


def run_command(db, args, today):
    if args.command == "fill-gaps":
        return fill_gaps(db)
    try:
        mongo.apply_schema(db)
        live = {**bhavcopy.listed("BZ", today), **nse_mcp.equity_symbols()}
        store.update_symbols(db, live, symbol_changes.load())
    except FAILURES as error:
        print(f"Could not start: {error}", file=sys.stderr)
        return 1

    wanted = set(args.symbols.upper().split(",")) if args.symbols else set(live)
    unknown = wanted - live.keys()
    if unknown:
        print(f"Not in the equity list: {', '.join(sorted(unknown))}", file=sys.stderr)
    symbols = wanted & live.keys()

    # Adjustments come first, so that new rows are written already adjusted.
    failures = adjust.refresh(db, sorted(symbols), today)
    if args.command == "historical":
        failures += historical(db, symbols, args.since, args.reload)
    elif args.date:
        failures += daily_on(db, symbols, args.date)
    else:
        failures += daily_latest(db, symbols, live)

    if args.command == "daily" and (args.date is None or args.date == today):
        try:
            failures += index_constituents.refresh_due_indexes(db, today)
        except index_constituents.FETCH_ERRORS as error:
            failures.append(f"index constituents: {error}")

    return report(failures)
