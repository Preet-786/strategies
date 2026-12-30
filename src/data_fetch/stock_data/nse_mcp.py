"""Client for the two public NSE MCP servers."""
import calendar
import json
import string
import time
import urllib.request
from datetime import date
from http.client import HTTPException

BHAVCOPY = "https://mcp.nseindia.in/bhavcopy/cm/mcp"
LIVE = "https://mcp.nseindia.in/cmmkt/mcp"
SERIES = ("EQ", "BE", "BZ")  # preferred first
SEARCH_LIMIT = 500  # the live server returns no more than this per search
ATTEMPTS = 6  # waits add up to about a minute, to ride out a dropped connection
HISTORY_FIRST_DAY = date(2021, 8, 13)  # the server's earliest data
HISTORY_START = date(2021, 8, 1)


class McpError(Exception):
    pass


def call(url, tool, arguments):
    """Call one tool and return its JSON reply, retrying network failures."""
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": tool, "arguments": arguments}}
    request = urllib.request.Request(url, json.dumps(body).encode(), {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "generic-client/0.1",
    })
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                text = response.read().decode()
            if text.startswith(("event:", "data:")):
                text = next(line[5:] for line in text.splitlines() if line.startswith("data:"))
            result = json.loads(text)["result"]
            if result.get("isError"):
                raise McpError(f"{tool}: {result['content'][0]['text']}")
            return json.loads(result["content"][0]["text"])
        except (OSError, HTTPException, ValueError, KeyError, IndexError, StopIteration) as error:
            if attempt == ATTEMPTS:
                raise McpError(f"{tool}: {error!r}") from error
            time.sleep(2 ** attempt)


def equity_symbols():
    """All EQ and BE stocks in the live feed, as {symbol: latest quote}."""
    letters = string.ascii_uppercase + string.digits
    pending, found = list(letters), {}
    while pending:
        prefix = pending.pop()
        reply = call(LIVE, "cm_get_equity_stocks", {"limit": SEARCH_LIMIT, "symbolFilter": prefix})
        if "stocks" not in reply:
            raise McpError(f"symbol search {prefix!r}: {reply}")
        # "...INAV" entries are ETFs' indicative values, which have no trades of their own.
        found.update({s["symbol"]: s for s in reply["stocks"]
                      if s["series"] in SERIES and not s["symbol"].endswith("INAV")})
        if len(reply["stocks"]) >= SEARCH_LIMIT:
            pending += [prefix + c for c in letters + "&-"]
    return found


def months_back(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def history(symbol, end):
    """Daily bars for the 3 months up to `end`. Empty if there are none."""
    reply = call(BHAVCOPY, "get_stock_history",
                 {"symbol": symbol, "months": 3, "endDate": end.isoformat()})
    if "error" in reply:
        # The server answers this way for a window before the stock was listed.
        if str(reply["error"]).startswith("Symbol not found"):
            return []
        raise McpError(f"{symbol}: {reply['error']}")
    return reply["data"]


def quotes(symbols):
    """Latest end-of-day quote for up to 50 symbols."""
    reply = call(BHAVCOPY, "get_bulk_quote", {"symbols": symbols})
    if "quotes" not in reply:
        raise McpError(f"bulk quote: {reply}")
    return reply["quotes"]


def corporate_actions(symbol, since, until):
    """Splits, bonuses, dividends and other events with an ex-date in the range."""
    # The server does not URL-encode the symbol, so "&" would cut it short.
    reply = call(BHAVCOPY, "get_corporate_actions", {
        "symbol": symbol.replace("&", "%26"),
        "fromDate": since.isoformat(), "toDate": until.isoformat()})
    if "actions" not in reply or "error" in reply:
        raise McpError(f"{symbol}: {reply.get('error', reply)}")
    return reply["actions"]
