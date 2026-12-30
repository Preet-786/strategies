# NSE Equity Prices in MongoDB Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Store daily prices for NSE equity stocks in MongoDB, fetched only from the NSE MCP servers.

**Architecture:** `schema/` defines the collections, `setup/` applies them, `src/data_fetch/nse_mcp.py` talks to the servers, `src/data_fetch/store.py` writes to MongoDB, `src/data_fetch/fetch.py` has the `historical` and `daily` commands.

**Tech Stack:** Python 3.14 in `.env/`, `pymongo`, `unittest`.

**Spec:** `plans/2026-12-26-mongodb-mcp-design.md`

## Global Constraints

- Only the MCP servers are fetched from. No P/E.
- `MONGO_URI` default `mongodb://localhost:12202/?directConnection=true`; `MONGO_DB` default `stock-data`.
- Series `EQ` and `BE`. History from 2021-08-01.
- Upsert on `symbol` + `date`; a stored value is never replaced by null.
- A failed symbol or batch is reported, the rest continue, exit status 1.
- Tests use the database `stock-data-unittest`, never `stock-data`. No git repository, so no commits.

## Review Focus

- Symbol search returns exactly 500 rows: it is split, not truncated (Task 2).
- History window before listing answers "Symbol not found": treated as empty; any other error fails the symbol (Task 2).
- Symbol crawl comes back empty: `StockInfo` is left unchanged (Task 3).
- Interrupted or partly failed history load: the symbol is not marked loaded (Task 3).
- Quote for a stock that did not trade today: confirmed against history and stored under its own date (Task 3).

### Task 1: Schema and setup

**Files:** Create `schema/stock_price_daily.json`, `schema/stock_info.json`, `setup/init_db.py`, `setup/setup.sh`, `setup/requirements.txt`, `src/utils/mongo.py`, `tests/test_fetch.py`

**Produces:** `mongo.connect(uri=None, name=None) -> Database`, `mongo.apply_schema(db) -> None`. Each schema file holds `collection`, `indexes` (`keys`, `unique`) and `validator`.

- [x] Test: after `apply_schema` twice, a document with a text `close` is rejected and a duplicate `symbol` + `date` is rejected
- [x] Run, confirm failure
- [x] Implement; run, confirm pass

### Task 2: MCP client

**Files:** Create `src/data_fetch/nse_mcp.py`

**Produces:** `call(url, tool, arguments) -> dict`, `equity_symbols() -> dict[str, dict]`, `history(symbol, end) -> list[dict]`, `quotes(symbols) -> list[dict]`, `months_back(day, months) -> date`

- [x] Tests: a 500-row search is split; "Symbol not found" gives `[]`; other errors raise `McpError`; `months_back(date(2026,5,31), 3) == date(2026,2,28)`
- [x] Run, confirm failure
- [x] Implement with 3 attempts per request; run, confirm pass

### Task 3: Storage and commands

**Files:** Create `src/data_fetch/store.py`, `src/data_fetch/fetch.py`; rewrite `README.md`

**Produces:** `store.upsert_prices(db, docs) -> None`, `store.update_symbols(db, symbols) -> None`, `fetch.main(argv) -> int` with `historical [--symbols --reload --since]` and `daily [--symbols --date]`

- [x] Tests: re-upsert keeps `turnover`; empty crawl raises and changes nothing; failed symbol is not marked loaded and others are; a quote that differs from the live feed is confirmed against history, and dropped if not `EQ`/`BE`
- [x] Run, confirm failure
- [x] Implement; run, confirm pass

### Task 4: Live check

- [x] Run `setup/setup.sh` against `stock-data`
- [x] In a throwaway database, load a few symbols' history and run `daily` for all symbols; compare with the server

## Notes from the build

- "Confirm failure" steps: the first test run failed on the missing modules, before any of them was written.
- The live check found `INAV` entries in the symbol list and block-deal rows in bulk quotes. Both were fixed, each with a failing test first; see the spec.
- Code was later moved into `src/data_fetch/`, `src/utils/` and `src/strategies/`.
