"""Fetch and store broad-market Nifty constituents for a monthly signal session."""

import argparse
import csv
import sys
from codecs import iterdecode
from datetime import date, datetime, time
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from pymongo.errors import PyMongoError

from utils import mongo
from utils.index_constituents import (
    MONTHLY_COLLECTION,
    NIFTY_500,
    NIFTY_500_MAX_AGE_DAYS,
    equity_symbols,
    parse_members,
    save_snapshot,
)

CONSTITUENT_URL = "https://www.niftyindices.com/IndexConstituent/"
INDEX_FILES = {
    "NIFTY_50": ("ind_nifty50list.csv", 50),
    "NIFTY_NEXT_50": ("ind_niftynext50list.csv", 50),
    "NIFTY_100": ("ind_nifty100list.csv", 100),
    "NIFTY_200": ("ind_nifty200list.csv", 200),
    NIFTY_500: ("ind_nifty500list.csv", 500),
    "NIFTY_MIDCAP_50": ("ind_niftymidcap50list.csv", 50),
    "NIFTY_MIDCAP_100": ("ind_niftymidcap100list.csv", 100),
    "NIFTY_MIDCAP_150": ("ind_niftymidcap150list.csv", 150),
    "NIFTY_MIDCAP_SELECT": ("ind_niftymidcapselect_list.csv", 25),
    "NIFTY_SMALLCAP_50": ("ind_niftysmallcap50list.csv", 50),
    "NIFTY_SMALLCAP_100": ("ind_niftysmallcap100list.csv", 100),
    "NIFTY_SMALLCAP_250": ("ind_niftysmallcap250list.csv", 250),
    "NIFTY_SMALLCAP_500": ("ind_NiftySmallcap500_list.csv", 500),
    "NIFTY_MICROCAP_250": ("ind_niftymicrocap250_list.csv", 250),
    "NIFTY_LARGEMIDCAP_250": ("ind_niftylargemidcap250list.csv", 250),
    "NIFTY_MIDSMALLCAP_400": ("ind_niftymidsmallcap400list.csv", 400),
    "NIFTY_TOTAL_MARKET": ("ind_niftytotalmarket_list.csv", 750),
}
FETCH_ERRORS = (OSError, HTTPException, PyMongoError, ValueError, csv.Error)


def refresh_due_indexes(db, today):
    """Capture each index once per calendar window starting on the 1st and 15th."""
    start = datetime.combine(today.replace(day=1 if today.day < 15 else 15), time.min)
    end = datetime.combine(today, time.min)
    updated = set(
        db.IndexConstituentsMonthly.distinct(
            "index",
            {
                "month": today.strftime("%Y-%m"),
                "$or": [
                    {"asOf": {"$gte": start, "$lte": end}},
                    {
                        "captures": {
                            "$elemMatch": {"asOf": {"$gte": start, "$lte": end}}
                        }
                    },
                ],
            },
        )
    )
    failures = []
    for index in INDEX_FILES:
        if index in updated:
            continue
        try:
            members, source = fetch_members(index, None)
            save_snapshot(db, index, today, members, source)
            print(f"{today} {index}: saved {len(members)} constituents", flush=True)
        except FETCH_ERRORS as error:
            failures.append(f"{index} constituents: {error}")
    return failures


def fetch_members(index, path):
    filename, nominal_count = INDEX_FILES[index]
    # Official files can include additional securities during corporate actions.
    if path is not None:
        with path.open(encoding="utf-8-sig", newline="") as file:
            return (
                parse_members(
                    csv.DictReader(file),
                    expected_count=nominal_count,
                    allow_extra=True,
                    require_series=True,
                ),
                path.name,
            )
    source = CONSTITUENT_URL + filename
    request = Request(source, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        members = parse_members(
            csv.DictReader(iterdecode(response, "utf-8-sig")),
            expected_count=nominal_count,
            allow_extra=True,
            require_series=True,
        )
    return members, source


def latest_price_date(db):
    row = db.StockPriceDaily.find_one({}, {"date": 1}, sort=[("date", -1)])
    return row["date"].date() if row else None


def refresh_nifty_500(db, today):
    """Return the snapshot date and whether the latest list was fetched."""
    snapshot = db.IndexConstituentsMonthly.find_one(
        {"index": NIFTY_500, "asOf": {"$lte": datetime.combine(today, time.min)}},
        {"asOf": 1},
        sort=[("month", -1)],
    )
    if snapshot:
        current = snapshot["asOf"].date()
        if (today - current).days <= NIFTY_500_MAX_AGE_DAYS:
            return current, False

    session = latest_price_date(db)
    if (
        session is None
        or session > today
        or session.strftime("%Y-%m") != today.strftime("%Y-%m")
        or (today - session).days > NIFTY_500_MAX_AGE_DAYS
    ):
        raise ValueError(
            "Load current-month stock prices before saving the live constituent list."
        )
    members, source = fetch_members(NIFTY_500, None)
    mongo.apply_schema(db, collections={MONTHLY_COLLECTION})
    save_snapshot(db, NIFTY_500, session, members, source)
    return session, True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        required=True,
        help="Final trading session of the snapshot month",
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--index",
        choices=INDEX_FILES,
        action="append",
        help="Index to fetch. Repeat for multiple indices. Default: NIFTY_500.",
    )
    selection.add_argument(
        "--all", action="store_true", help="Fetch all supported indices."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        help="Verified historical constituent file. Defaults to the latest NSE Indices download.",
    )
    args = parser.parse_args(argv)
    indices = (
        tuple(INDEX_FILES)
        if args.all
        else tuple(dict.fromkeys(args.index or [NIFTY_500]))
    )
    if args.csv and len(indices) != 1:
        parser.error("--csv requires a single index")

    db = mongo.connect()
    try:
        if args.csv is None:
            today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
            if args.as_of > today or args.as_of.strftime("%Y-%m") != today.strftime(
                "%Y-%m"
            ):
                raise ValueError(
                    "Use --csv for a historical month. NSE publishes a rolling list."
                )
            if latest_price_date(db) != args.as_of:
                raise ValueError(
                    "Fetch prices through the signal session before saving the live list."
                )
        mongo.apply_schema(db, collections={MONTHLY_COLLECTION})
        failed = False
        for index in indices:
            try:
                members, source = fetch_members(index, args.csv)
                save_snapshot(db, index, args.as_of, members, source)
            except FETCH_ERRORS as error:
                failed = True
                print(f"Could not save {index} membership: {error}", file=sys.stderr)
                continue
            print(
                f"{args.as_of} {index}: saved {len(members)} constituents "
                f"({len(equity_symbols(members))} equity symbols) in {db.name}.",
                flush=True,
            )
    except FETCH_ERRORS as error:
        print(f"Could not start constituent fetch: {error}", file=sys.stderr)
        return 1
    finally:
        db.client.close()
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
