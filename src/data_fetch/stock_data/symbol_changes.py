"""NSE's list of renamed symbols. The MCP servers have no such list, so it is read from NSE's file."""
import csv
import io
import urllib.request
from datetime import datetime

URL = "https://nsearchives.nseindia.com/content/equities/symbolchange.csv"


def parse(text):
    """(old, new, effective date) for every rename, newest first."""
    changes = []
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 4:
            continue
        # Company names may hold commas, so count the other columns from the end.
        old, new, effective = (value.strip() for value in row[-3:])
        try:
            changes.append((old, new, datetime.strptime(effective, "%d-%b-%Y")))
        except ValueError:  # the header
            continue
    return sorted(changes, key=lambda change: change[2], reverse=True)


def load():
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        changes = parse(response.read().decode("latin-1"))
    if not changes:
        raise ValueError("symbol change file has no rows")
    return changes


def previous(symbol, changes):
    """Earlier symbols of the company now trading as `symbol`, newest first.

    Each was in use from `from` (None if unknown) up to, not including, `until`.
    """
    found, before = [], datetime.max
    while True:
        match = next((c for c in changes if c[1] == symbol and c[2] < before), None)
        if match is None:
            break
        symbol, before = match[0], match[2]
        found.append({"symbol": symbol, "from": None, "until": before})
    for newer, older in zip(found, found[1:]):
        newer["from"] = older["until"]
    return found
