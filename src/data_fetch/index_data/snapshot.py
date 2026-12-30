"""NSE's daily index snapshot: every price index, one CSV per trading day.

Parsing and name matching are taken from cusp_money/public-data,
temporal/utils/benchmark/nse_utils.py.
"""
import csv
import io
import re
import time
import urllib.error
import urllib.request
from datetime import datetime
from http.client import HTTPException

URL = "https://niftyindices.com/Daily_Snapshot/ind_close_all_{:%d%m%Y}.csv"
COLUMNS = [
    "Index Name", "Index Date", "Open Index Value", "High Index Value", "Low Index Value",
    "Closing Index Value", "Points Change", "Change(%)", "Volume", "Turnover (Rs. Cr.)",
    "P/E", "P/B", "Div Yield",
]
ATTEMPTS = 5


def name_key(name):
    """A name compared without case, punctuation, spaces or a trailing "Index"."""
    return re.sub(r"index$", "", re.sub(r"[^a-z0-9]", "", str(name or "").lower()))


def _number(value, zero_is_value=True):
    """float(value), or None if missing. For PE, PB and yield, 0 means unset."""
    try:
        number = float(value.strip())
    except ValueError:
        return None
    return None if number != number or (number == 0 and not zero_is_value) else number


def parse(text, day):
    """The rows of `day`, or None if the answer is not a snapshot (closed days answer with a page)."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or [c.strip() for c in lines[0].split(",")] != COLUMNS:
        return None
    rows = []
    for fields in csv.reader(io.StringIO("\n".join(lines[1:]))):
        if len(fields) != len(COLUMNS):  # blank or cut off
            continue
        try:
            row_day = datetime.strptime(fields[1].strip(), "%d-%m-%Y").date()
        except ValueError:
            continue
        close = _number(fields[5])
        if row_day != day or close is None:
            continue
        volume, crore = _number(fields[8]), _number(fields[9])
        rows.append({
            "name": fields[0].strip(), "open": _number(fields[2]), "high": _number(fields[3]),
            "low": _number(fields[4]), "close": close,
            "pe": _number(fields[10], False), "pb": _number(fields[11], False),
            "div_yield": _number(fields[12], False),
            "volume": None if volume is None else int(volume),
            "turnover": None if crore is None else round(crore * 1e7, 2),  # the file gives crore
        })
    return rows


def download(day):
    """The day's file as text, or None if NSE has none."""
    request = urllib.request.Request(URL.format(day), headers={"User-Agent": "generic-client/0.1"})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if attempt == ATTEMPTS:
                raise
        except (OSError, HTTPException):
            if attempt == ATTEMPTS:
                raise
        time.sleep(2 ** attempt)
