"""Point-in-time NSE membership snapshots linked to the price store."""

import hashlib
import json
from pathlib import Path

import pandas as pd

SOURCE = Path(__file__).with_name("data") / "nifty_intervals.csv"
END = "2026-12-24"
FIRST = "2023-12-31"
COUNTS = {
    "NIFTY_500": 500,
    "NIFTY_MIDCAP_150": 150,
    "NIFTY_SMALLCAP_250": 250,
    "NIFTY_MICROCAP_250": 250,
}
UNION = "COMBINED"


def constituents(intervals, day, symbols):
    """Map only unambiguous tickers, retaining gaps for the coverage audit."""
    live = intervals[
        (intervals.valid_from <= day)
        & (intervals.valid_to.isna() | (day < intervals.valid_to))
    ]
    rows = live[["index_name", "symbol"]].copy()
    rows["universe"] = rows.pop("index_name").str.upper().str.replace(" ", "_")
    if (
        rows.duplicated(["universe", "symbol"]).any()
        or rows.groupby("universe").size().to_dict() != COUNTS
    ):
        raise ValueError(f"Invalid constituent counts on {day}")
    combined = rows.drop_duplicates("symbol").assign(universe=UNION)
    if len(combined) != 750:
        raise ValueError(f"Unexpected index overlap on {day}")
    return (
        pd.concat([rows, combined], ignore_index=True)
        .assign(date=day)
        .merge(symbols, on="symbol", how="left", validate="many_to_one")
    )


def memberships(folder, out, *, source=SOURCE, first=FIRST, end=END):
    out.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(
        source,
        parse_dates=["valid_from", "valid_to"],
        keep_default_na=False,
        na_values={"valid_to": [""]},
    )
    if (
        not pd.Timestamp(FIRST)
        <= pd.Timestamp(first)
        <= pd.Timestamp(end)
        <= pd.Timestamp(END)
    ):
        raise ValueError(f"Pinned membership covers {FIRST} through {END}")
    symbols = pd.read_parquet(
        folder / "prices.parquet", columns=["stockId", "symbol"]
    ).drop_duplicates()
    if symbols.stockId.duplicated().any() or symbols.symbol.duplicated().any():
        raise ValueError("Ambiguous stock mapping. Resolve symbol history first.")
    dates = set(pd.concat([data.valid_from, data.valid_to]).dropna())
    dates = sorted(
        {pd.Timestamp(first)}
        | {d for d in dates if pd.Timestamp(first) < d <= pd.Timestamp(end)}
    )
    full = pd.concat([constituents(data, d, symbols) for d in dates], ignore_index=True)
    full[full.stockId.isna()].to_csv(out / "unmatched.csv", index=False)
    full.dropna(subset=["stockId"]).to_csv(out / "membership.csv", index=False)
    metadata = {
        "intervals_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "stock_snapshot": folder.name,
        "membership_dates": [str(d) for d in dates],
        "expected": COUNTS | {UNION: 750},
    }
    (out / "source.json").write_text(json.dumps(metadata, indent=2))
    return out / "membership.csv"
