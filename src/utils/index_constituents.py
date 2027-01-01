"""Read and store point-in-time Nifty index membership."""

from datetime import UTC, datetime, time, timedelta

from data_fetch.stock_data.nse_mcp import SERIES

NIFTY_500 = "NIFTY_500"
NIFTY_500_MAX_AGE_DAYS = 25
MONTHLY_COLLECTION = "IndexConstituentsMonthly"


def parse_members(rows, *, expected_count=500, allow_extra=False, require_series=False):
    members = []
    for row in rows:
        symbol = (row.get("Symbol") or row.get("symbol") or "").strip()
        series = row.get("Series", row.get("series"))
        if require_series or "Series" in row or "series" in row:
            if not series or not series.strip():
                raise ValueError("Each constituent needs its NSE series")
            series = series.strip().upper()
        members.append({"symbol": symbol, "series": series})
    symbols = {row["symbol"] for row in members}
    count = len(members)
    too_few = count < expected_count
    too_many = count > expected_count and not allow_extra
    if too_few or too_many or count != len(symbols) or "" in symbols:
        expected = f"at least {expected_count}" if allow_extra else str(expected_count)
        raise ValueError(
            f"Expected {expected} distinct symbols, found {len(members)} rows"
        )
    return members


def equity_symbols(members):
    return {
        row["symbol"]
        for row in members
        if row["series"] is None or row["series"] in SERIES
    }


def save_snapshot(db, index, as_of, members, source):
    key = {"index": index, "month": as_of.strftime("%Y-%m")}
    day = datetime.combine(as_of, time.min)
    fields = ("asOf", "members", "source", "updatedAt")
    capture = {
        "asOf": day,
        "members": members,
        "source": source,
        "updatedAt": datetime.now(UTC),
    }
    # Preserve the original record when first adding history to a legacy month.
    legacy = {
        "$cond": [
            {"$eq": [{"$type": "$asOf"}, "date"]},
            [{field: f"${field}" for field in fields}],
            [],
        ]
    }
    db.IndexConstituentsMonthly.update_one(
        key,
        [
            {
                "$set": {
                    "captures": {
                        "$sortArray": {
                            "input": {
                                "$concatArrays": [
                                    {
                                        "$filter": {
                                            "input": {"$ifNull": ["$captures", legacy]},
                                            "as": "capture",
                                            "cond": {"$ne": ["$$capture.asOf", day]},
                                        }
                                    },
                                    [{"$literal": capture}],
                                ]
                            },
                            "sortBy": {"asOf": -1},
                        }
                    }
                }
            },
            {
                "$set": {
                    field: {"$arrayElemAt": [f"$captures.{field}", 0]}
                    for field in fields
                }
            },
        ],
        upsert=True,
    )


def load_equity_snapshot(db, as_of, *, index=NIFTY_500, max_age_days=0):
    label = index.replace("_", " ").title()
    day = datetime.combine(as_of, time.min)
    monthly = db.IndexConstituentsMonthly.find_one(
        {"index": index, "month": as_of.strftime("%Y-%m")},
        {"captures": 1, "asOf": 1, "members": 1},
    )
    cutoff = day - timedelta(days=max_age_days)
    snapshot = next(
        (
            saved
            for saved in (monthly.get("captures", [monthly]) if monthly else [])
            if cutoff <= saved["asOf"] <= day
        ),
        None,
    )
    if snapshot is None:
        raise ValueError(
            f"No {label} monthly snapshot for {as_of}. Run "
            f"python -m data_fetch.index_constituents --index {index} --as-of {as_of} "
            "or use Fetch latest Nifty 500 in the planner."
        )
    symbols = equity_symbols(snapshot["members"])
    if not symbols:
        raise ValueError(f"{label} snapshot for {as_of} has no eligible equity symbols")
    return symbols
