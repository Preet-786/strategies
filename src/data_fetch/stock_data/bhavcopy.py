"""Fill missing days from NSE's daily bhavcopy files.

The MCP server returns one row per symbol and date, and for a company with listed bonds it
is often a bond's row. The daily files list every series, so the share's row can be taken
from them.
"""
import csv
import io
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPException

from bson.int64 import Int64
from pymongo.errors import PyMongoError

from data_fetch.stock_data import nse_mcp, store
from data_fetch.stock_data.adjust import reapply, store_inferred_splits

URL = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{:%d%m%Y}.csv"
# The older format, published until July 2024. Used where the file above is not a CSV.
OLD_URL = ("https://nsearchives.nseindia.com/content/historical/EQUITIES/{year}/{month}/"
           "cm{day:02d}{month}{year}bhav.csv.zip")
# The newer file's column names, mapped from the older file's.
OLD_COLUMNS = {"OPEN": "OPEN_PRICE", "HIGH": "HIGH_PRICE", "LOW": "LOW_PRICE", "CLOSE": "CLOSE_PRICE",
               "PREVCLOSE": "PREV_CLOSE", "TOTTRDQTY": "TTL_TRD_QNTY", "TIMESTAMP": "DATE1"}
WORKERS = 4
ATTEMPTS = 5


def _get(url):
    """The body at `url`, or None if there is none."""
    request = urllib.request.Request(url, headers={"User-Agent": "generic-client/0.1"})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if attempt == ATTEMPTS:
                raise
        except (OSError, HTTPException):
            if attempt == ATTEMPTS:
                raise
        time.sleep(2 ** attempt)


def download(day):
    """The day's file as text, or None if NSE has none."""
    body = _get(URL.format(day))
    return None if body is None else body.decode("latin-1")


def download_old(day):
    """The day's older format file as text, or None if NSE has none."""
    body = _get(OLD_URL.format(year=day.year, month=f"{day:%b}".upper(), day=day.day))
    if body is None:
        return None
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        return archive.read(archive.namelist()[0]).decode("latin-1")


def parse(text, day):
    """The EQ and BE rows of `day`, by symbol.

    Rows of any other date are ignored: on some holidays the file repeats the day before.
    """
    if not text.startswith("SYMBOL"):
        raise ValueError("not a bhavcopy file")
    reader = csv.DictReader(io.StringIO(text), skipinitialspace=True)
    if "TOTTRDQTY" in reader.fieldnames:  # the older format
        reader.fieldnames = [OLD_COLUMNS.get(name, name) for name in reader.fieldnames]
    wanted, rows = day.strftime("%d-%b-%Y"), {}
    for r in reader:
        symbol, series = r["SYMBOL"], r["SERIES"]
        if series not in nse_mcp.SERIES or r["DATE1"].title() != wanted:
            continue
        if symbol in rows and nse_mcp.SERIES.index(rows[symbol]["series"]) < nse_mcp.SERIES.index(series):
            continue
        try:
            turnover = (float(r["TOTTRDVAL"]) if "TOTTRDVAL" in r  # rupees
                        else round(float(r["TURNOVER_LACS"]) * 100_000, 2))
        except ValueError:
            turnover = None
        rows[symbol] = {
            "symbol": symbol, "series": series,
            "date": datetime(day.year, day.month, day.day, tzinfo=timezone.utc),
            "open": float(r["OPEN_PRICE"]), "high": float(r["HIGH_PRICE"]),
            "low": float(r["LOW_PRICE"]), "close": float(r["CLOSE_PRICE"]),
            "prevClose": float(r["PREV_CLOSE"]), "volume": Int64(r["TTL_TRD_QNTY"]),
            "turnover": turnover,
        }
    return rows


def listed(series, today):
    """{symbol: {"series": series}} of that series in the latest file of the last 10 days.

    The live feed, which the symbol list comes from, leaves out BZ.
    """
    for back in range(10):
        day = today - timedelta(days=back)
        text = download(day)
        rows = parse(text, day) if text and text.startswith("SYMBOL") else {}
        if rows:
            return {symbol: {"series": series} for symbol, row in rows.items() if row["series"] == series}
    raise ValueError("no bhavcopy file in the last 10 days")


def _names(db):
    """{symbol as traded: [(from, until, current symbol, stockId)]}."""
    names = {}
    for info in db.StockInfo.find():
        previous = info.get("previousSymbols", [])
        current_from = previous[0]["until"] if previous else None
        periods = [(info["symbol"], current_from, None)]
        periods += [(p["symbol"], p["from"], p["until"]) for p in previous]
        for symbol, start, until in periods:
            names.setdefault(symbol, []).append((start, until, info["symbol"], info["stockId"]))
    return names


def _missing(db, names, day, rows):
    """The rows of a day that are not stored yet, under current symbols."""
    at = datetime(day.year, day.month, day.day)
    have = {r["stockId"] for r in db.StockPriceDaily.find({"date": at}, {"stockId": 1})}
    docs = []
    for symbol, row in rows.items():
        for start, until, current, stock_id in names.get(symbol, []):
            if stock_id not in have and (start is None or start <= at) and (until is None or at < until):
                docs.append({**row, "symbol": current})
                have.add(stock_id)
                break
    return docs


def fill(db, start, end):
    """Add missing rows from `start` to `end`. Returns (rows added by symbol, failures)."""
    names = _names(db)
    added, failures = {}, []
    days = [start + timedelta(days=n) for n in range((end - start).days + 1)]

    def fetch(day):
        text = download(day)  # weekends too: there are occasional weekend sessions
        if text is not None and text.startswith("PK"):  # NSE sometimes puts up a spreadsheet
            text = download_old(day)
            if text is None:
                raise ValueError("the file is a spreadsheet and there is no older format one")
        return {} if text is None else parse(text, day)

    pool = ThreadPoolExecutor(max_workers=WORKERS)
    try:
        futures = {pool.submit(fetch, day): day for day in days}
        for number, future in enumerate(as_completed(futures), 1):
            day = futures[future]
            try:
                docs = _missing(db, names, day, future.result())
                store.upsert_prices(db, docs)
                for doc in docs:
                    added[doc["symbol"]] = added.get(doc["symbol"], 0) + 1
            except (OSError, HTTPException, ValueError, KeyError, csv.Error, zipfile.BadZipFile,
                    PyMongoError) as error:
                failures.append(f"{day}: {error}")
            if number % 200 == 0 or number == len(futures):
                print(f"days {number}/{len(futures)}, {sum(added.values())} rows added, "
                      f"{len(failures)} failed", flush=True)
    finally:
        # On an unexpected error, do not sit silently through the remaining downloads.
        pool.shutdown(cancel_futures=True)

    # The new rows may show splits that the gaps had hidden.
    for symbol in sorted(added):
        stock_id = db.StockInfo.find_one({"symbol": symbol})["stockId"]
        rows = list(db.StockPriceDaily.find({"stockId": stock_id}))
        before = db.CorporateActions.count_documents({"stockId": stock_id})
        store_inferred_splits(db, symbol, rows)
        if db.CorporateActions.count_documents({"stockId": stock_id}) != before:
            reapply(db, stock_id, date.today())
    return added, failures
