# NSE equity data and strategies

Daily prices for NSE equity stocks (`EQ`, `BE` and `BZ`), fetched from NSE's MCP servers into MongoDB.
Renames come from NSE's symbol change file, the one source that is not MCP.

Collections: `StockInfo`, `StockPriceDaily` and `CorporateActions`, linked by `stockId`.

## Layout

    schema/            collection definitions, enforced by MongoDB
    setup/             one-step setup
    src/data_fetch/    fetching: stock_data/ and index_data/
    src/utils/         common helpers (MongoDB connection)
    src/strategies/    trading strategies
    src/execution/     weekly signals and manual fill tracking
    plans/             design and plan
    tests/

## Setup

MongoDB must be running. Then:

    ./setup/setup.sh

Settings, if the defaults don't fit: `MONGO_URI` (`mongodb://localhost:12202/?directConnection=true`)
and `MONGO_DB` (`stock-data`).

## Fetch

    .env/bin/python -m data_fetch.stock_data historical          # full history; re-run to resume
    .env/bin/python -m data_fetch.stock_data fill-gaps           # days the MCP server lacks; run after historical
    .env/bin/python -m data_fetch.stock_data daily               # latest trading day
    .env/bin/python -m data_fetch.stock_data daily --date 2026-12-22
    .env/bin/python -m data_fetch.stock_data daily --symbols TCS,INFY

## Strategy

The [NSE Weekly Volume Momentum backtest](src/strategies/nse_weekly_volume_momentum/README.md) includes the selected strategy, a MongoDB or snapshot-based runner, and the research comparisons.

[Swing strategy research](src/strategies/research/README.md) compares daily setups, one folder each.

The [execution workspace](src/execution/README.md) scans the current strategy basket and records fills in MongoDB.

## Test

Needs MongoDB; uses the `stock-data-unittest` database and drops it afterwards.

    .env/bin/python -m unittest discover -s tests

## Know before using the data

- `open`, `high`, `low`, `close` are actual prices; use the `adj*` fields for backtests.
- History starts in August 2021.
- Splits and consolidations missing from corporate actions (mostly ETF units) are inferred from prices and stored as `INFERRED_SPLIT` or `INFERRED_CONSOLIDATION`.
- For companies with listed bonds (NTPC, PFC, IFCI and others) the MCP server often returns the bond row instead of the share. `fill-gaps` takes those days from NSE's daily bhavcopy files.
  Splits smaller than 1:5 that the server does not list are missed.
- Renamed stocks keep their history: one `stockId` per stock, using NSE's symbol change file.
- `adj*` fields cover splits, bonuses and consolidations. Dividends, rights and demergers are not adjusted.
- Delisted stocks are missing, which flatters backtests.
- Some dates are empty where the server returns a `T0` or block-deal row in place of `EQ`.

## Index data

    .env/bin/python setup/copy_index_data.py          # IndexInfo, and NSE price rows of IndexPrice, from test-db-public-data
    .env/bin/python -m data_fetch.index_data          # price indices since the latest stored day
    .env/bin/python -m data_fetch.index_data --since 2026-12-01
    .env/bin/python -m data_fetch.index_data --since 2012-11-01 --volume-only   # volume for stored history

New days come from NSE's daily index snapshot CSV, which has price-return indices only (with PE, PB
and dividend yield, volume and turnover). `IndexPrice` holds no total-return or BSE rows (`IndexInfo` still lists those indices). `record_date` is epoch
seconds, as in the source database, unlike the stock collections, which use dates.
