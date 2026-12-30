"""Read-only snapshots. No Mongo queries during simulation."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

import pandas as pd

from utils.mongo import connect

CACHE = Path(__file__).resolve().parents[2] / ".cache" / "market_data"
INDICES = (
    "NIFTY 50",
    "NIFTY 100",
    "NIFTY 200",
    "NIFTY 500",
    "NIFTY MIDCAP 150",
    "NIFTY SMALLCAP 250",
    "NIFTY MICROCAP 250",
    "INDIA VIX",
)
FIELDS = [
    "stockId",
    "symbol",
    "series",
    "date",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "turnover",
    "adjFactor",
]


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def snapshot(end=None, refresh=False, *, cache=CACHE, database=None):
    import pyarrow as pa
    import pyarrow.parquet as pq

    db = connect(name=database)
    try:
        query = {"date": {"$lte": pd.Timestamp(end).to_pydatetime()}} if end else {}
        last = db.StockPriceDaily.find_one(query, {"date": 1}, sort=[("date", -1)])
        if not last:
            raise ValueError(f"No prices in {db.name}")
        until = (
            min(pd.Timestamp(end), pd.Timestamp(last["date"]))
            if end
            else pd.Timestamp(last["date"])
        )
        limit = {"$lte": until.to_pydatetime()}
        key = hashlib.sha256(
            str((db.client.address, db.name, FIELDS)).encode()
        ).hexdigest()[:10]
        folder = cache / f"{key}-{until.date()}"
        folder.mkdir(parents=True, exist_ok=True)
        if refresh or not (folder / "source.json").exists():
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                tmp = Path(tmp)
                fields = {f: 1 for f in FIELDS}
                cursor = db.StockPriceDaily.find(
                    {"date": limit}, {"_id": 0, **fields}, batch_size=10000
                )
                schema = pa.schema(
                    [
                        (
                            f,
                            pa.string()
                            if f in FIELDS[:3]
                            else pa.timestamp("ms")
                            if f == "date"
                            else pa.float64(),
                        )
                        for f in FIELDS
                    ]
                )
                with pq.ParquetWriter(
                    tmp / "prices.parquet", schema, compression="zstd"
                ) as writer:
                    batch = []
                    for row in cursor:
                        row["stockId"] = str(row["stockId"])
                        batch.append(row)
                        if len(batch) == 100000:
                            writer.write_table(
                                pa.Table.from_pylist(batch, schema=schema)
                            )
                            batch.clear()
                    if batch:
                        writer.write_table(pa.Table.from_pylist(batch, schema=schema))
                events = list(
                    db.CorporateActions.find(
                        {"exDate": limit},
                        {
                            "_id": 0,
                            "stockId": 1,
                            "exDate": 1,
                            "priceFactor": 1,
                            "actionType": 1,
                            "purpose": 1,
                        },
                    )
                )
                for e in events:
                    e["stockId"] = str(e["stockId"])
                pd.DataFrame(
                    events,
                    columns=[
                        "stockId",
                        "exDate",
                        "priceFactor",
                        "actionType",
                        "purpose",
                    ],
                ).to_parquet(tmp / "actions.parquet")
                indices = {}
                for idx in db.IndexInfo.find():
                    name = idx["index_display_name"].upper()
                    if name not in INDICES:
                        continue
                    if idx["index_type"] == 2:
                        name += " TRI"
                    rows = db.IndexPrice.find(
                        {
                            "index_id": idx["index_id"],
                            "record_date": {"$lte": int(until.value // 10**9)},
                        },
                        {"close": 1, "record_date": 1},
                    )
                    data = {
                        r["record_date"]: r["close"] for r in rows if r.get("close")
                    }
                    if data:
                        indices[name] = data
                frame = pd.DataFrame(indices)
                frame.index = pd.to_datetime(frame.index, unit="s")
                frame.sort_index().to_parquet(tmp / "indices.parquet")
                hashes = {f.name: file_hash(f) for f in tmp.glob("*.parquet")}
                (tmp / "source.json").write_text(
                    json.dumps(
                        {
                            "database": db.name,
                            "cutoff": str(until.date()),
                            "hashes": hashes,
                        }
                    )
                )
                for name in [*hashes, "source.json"]:
                    os.replace(tmp / name, folder / name)
        return folder
    finally:
        db.client.close()
