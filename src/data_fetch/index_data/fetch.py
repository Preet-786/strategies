"""Load NSE price index values (and PE, PB, dividend yield) from the daily snapshot files.

By default, from the day after the latest stored one up to today.
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPException

from pymongo.errors import PyMongoError

from data_fetch.index_data import snapshot, store
from utils import mongo


WORKERS = 6


def _fetch(day):
    """(day, rows, error): downloads run in parallel, so errors are handed back."""
    try:
        text = snapshot.download(day)
        return day, None if text is None else snapshot.parse(text, day), None
    except (OSError, HTTPException) as error:
        return day, None, error


def _days(db, since, until):
    if since is None:
        last = db.IndexPrice.find_one({"index_type": store.PRICE_RETURN}, sort=[("record_date", -1)])
        if last is None:
            raise ValueError("IndexPrice is empty; copy it first or pass --since")
        since = datetime.fromtimestamp(last["record_date"], timezone.utc).date() + timedelta(days=1)
    return [since + timedelta(days=n) for n in range((until - since).days + 1)]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m data_fetch.index_data", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--since", type=date.fromisoformat, help="first day (default: after the latest stored)")
    parser.add_argument("--until", type=date.fromisoformat, default=date.today())
    parser.add_argument("--volume-only", action="store_true",
                        help="only add volume and turnover to rows already stored (needs --since)")
    args = parser.parse_args(argv)
    if args.volume_only and not args.since:
        parser.error("--volume-only needs --since")
    only = store.TRADED if args.volume_only else None

    db = mongo.connect()
    try:
        mongo.apply_schema(db)
        days = _days(db, args.since, args.until)
    except (PyMongoError, ValueError) as error:
        print(f"Could not start: {error}", file=sys.stderr)
        return 1

    failures, unknown = [], set()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for day, rows, error in pool.map(_fetch, days):  # in date order
            if error:
                failures.append(f"{day}: {error}")
                continue
            if not rows:
                print(f"{day}: no file (holiday, or not published yet)", flush=True)
                continue
            try:
                written, missing = store.save(db, day, rows, only)
            except PyMongoError as error:
                failures.append(f"{day}: {error}")
                continue
            unknown.update(missing)
            print(f"{day}: {written} rows written", flush=True)

    if unknown:
        print(f"{len(unknown)} names not in IndexInfo, skipped: {', '.join(sorted(unknown))}")
    for failure in failures:
        print(f"Failed {failure}", file=sys.stderr)
    return 1 if failures else 0
