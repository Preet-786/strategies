# NSE MCP live server monitor, 28 Dec 2026

Runs: 8 of 8 planned, 12:40 to 16:00 IST. The server was checked only during these runs.

## Result

The NSE MCP servers were available at every check and no request failed. The only stale price was UNIVPHOTO (BE),
in the 13:30, 14:30, 15:30 and 16:00 runs, with a time of about quarter past the previous hour. That pattern suggests
an illiquid stock traded in hourly call auctions rather than a server delay (not confirmed).

The stock counts include indicative NAV entries (symbols ending in INAV), which are not tradable stocks.
At 16:00 most timestamps were later than the 15:30 close, so a median age is not meaningful for that run.
The slowest request (62 s, one quote at 15:31) succeeded.

## Availability

- Requests: 560, failed: 0 (100.00% succeeded, retries counted)
- Live server answered the health check in 8 of 8 runs; historical server in 8
- Response time (successful): median 0.492 s, 95th percentile 1.123 s, slowest 62.048 s

## Coverage and freshness

A price is stale if its timestamp is over 5 minutes before the fetch (after 15:30, before the close). Age is measured the same way.

| Run | Stocks | Stale | Median age (s) | Oldest (s) | Took (s) | Failed prefixes |
|---|---|---|---|---|---|---|
| 12:40 | 3214 | 0 | 106 | 118 | 46 | - |
| 13:00 | 3214 | 0 | 41 | 77 | 41 | - |
| 13:30 | 3223 | 1 | 43 | 934 | 35 | - |
| 14:00 | 3223 | 0 | 38 | 61 | 35 | - |
| 14:30 | 3223 | 1 | 38 | 915 | 33 | - |
| 15:00 | 3223 | 0 | 93 | 117 | 34 | - |
| 15:30 | 3223 | 1 | 27 | 912 | 178 | - |
| 16:00 | 3223 | 1 | after close | 912 | 34 | - |

Distinct symbols seen: 3223. Not present in every run: 9.
Prefixes that hit the 500 cap (rows cut off): none.
BZ symbols never returned: none.

## Stale examples (last run)

- UNIVPHOTO: 2026-12-28 15:14:48
