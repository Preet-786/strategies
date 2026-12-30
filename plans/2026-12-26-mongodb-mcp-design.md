# Design: NSE equity prices in MongoDB

Status: approved 2026-12-26, with P/E removed from scope. Replaces the earlier CSV design.

## Intent

Keep daily prices for NSE equity stocks in MongoDB, fetched from the NSE MCP servers.

**Not included:** P/E, P/B, dividend yield, delivery quantity, index data, intraday data, scheduling.

## Approaches

With P/E out of scope, everything comes from the MCP servers. Earlier options (P/E from NSE's daily file, or MCP only without P/E) no longer differ.

## Folders

```
schema/    stock_info.json, stock_price_daily.json
setup/     setup.sh, requirements.txt, init_db.py
src/
  data_fetch/   MCP client, database writes, historical and daily commands
  utils/        MongoDB connection and schema, shared
  strategies/   empty, for trading strategies
tests/
```

- **`setup/setup.sh`** does everything on a fresh machine: creates `.env/`, installs `pymongo`, installs the superpowers plugin (skipped with a message if the `claude` command is not found), and runs `init_db.py`. Safe to run again. It expects MongoDB to be running already.
- **`schema/`** is the one definition of both collections, as JSON files in MongoDB's `$jsonSchema` format. `init_db.py` applies them as collection validators, so any program writing to the database is held to them.

Settings: `MONGO_URI` (default `mongodb://localhost:12202/?directConnection=true`) and `MONGO_DB` (default `stock-data`).

## Collections

**`StockPriceDaily`**: one document per symbol and date; unique index on `symbol` + `date`; index on `date`.

| Field | Type | Note |
|---|---|---|
| `symbol`, `series` | string | series is `EQ`, `BE` or `BZ` |
| `date` | date | trading date at 00:00 UTC |
| `open`, `high`, `low`, `close`, `prevClose` | double | unadjusted |
| `volume` | long | |
| `turnover` | double or null | rupees |
| `updatedAt` | date | |

**`StockInfo`**: one document per symbol; unique index on `symbol`: `series`, `isActive` (in the latest symbol list), `firstDate`, `lastDate`, `historyLoadedAt`, `updatedAt`.

## Fetching

**Symbol list** (`cm_get_equity_stocks`): search by first letter or digit, splitting any search that returns 500 rows. Keep `EQ` and `BE`, without the `INAV` entries (ETF indicative values). The live feed leaves out `BZ`, so stocks in that series are taken from the latest daily bhavcopy file and added to the list. A failed or empty crawl changes nothing in `StockInfo`.

**Historical, by symbol** (`get_stock_history`): 3 months per call, back to 2021-08-01 (the earliest data found was 2021-08-13), 4 symbols in parallel. A symbol is marked loaded only when all its calls succeed, so a re-run continues where it stopped.

**Daily, by date:**
- Latest trading day: `get_bulk_quote`, 50 symbols per call, for official prices. The quote does not name its series and is sometimes a block deal or `T0` row. It is used directly only when its date and volume match the live feed's `EQ`/`BE` row, which then supplies series and turnover; otherwise the row is taken from `get_stock_history`, and skipped if that is not `EQ` or `BE`.
- Missed or past dates (`--date`): `get_stock_history`, one call per symbol.
- A newly listed symbol is added to `StockInfo`, and the next historical run loads it.

## Adjusted prices

- `adjOpen`, `adjHigh`, `adjLow`, `adjClose`, `adjPrevClose`, `adjVolume`, `adjFactor` are stored beside the actual values.
- A row's factor is the product of the factors of all later ex-dates up to today, for splits, bonuses and consolidations (from face values). Preference-share "bonuses" are ignored. Dividends, rights and demergers are not adjusted.
- All corporate actions are kept in the `CorporateActions` collection, looked up again after 7 days, and a symbol's rows are recomputed when they change or an announced ex-date arrives.
- Checked on 459 past events: 455 factors matched the price move; three of the misses were preference-share issues.

## Stock identity and renames (added 2026-12-26)

- `stockId` is shared by `StockInfo`, `StockPriceDaily` and `CorporateActions`. It never changes; prices are unique on `stockId` + `date`.
- Renames come from `https://nsearchives.nseindia.com/content/equities/symbolchange.csv`. History under earlier symbols is loaded under the current one; corporate actions are already filed under it.
- ETF unit splits have no corporate action. A close falling to 1/5, 1/10, 1/20, 1/50, 1/100 or 1/1000 (within 10%) between nearby days, with NSE's previous close unchanged, no split or bonus within a week and no demerger or similar within a week, is stored as `INFERRED_SPLIT`. Smaller ETF splits are not detected.
- A previous close that is a whole multiple (2 or more) of the last close, with no action listed, is stored as `INFERRED_CONSOLIDATION`.
- The server returns one row per symbol and date. For companies with listed bonds it is often the bond row, so `fill-gaps` takes missing rows from NSE's daily `sec_bhavdata_full` files on nsearchives. Only rows not already stored are added. On some holidays the file repeats the previous day, so the date inside it is checked.
- The server cuts some 3-month windows short (around 27 December 2021), so the loader continues from the earliest date returned.
- A demerged company is a new stock with its own `stockId`; the demerger itself is not adjusted for.
- Historical order: corporate actions first, then prices, adjusted as they are written.
- Daily fetching with these changes is postponed.

## Known server gaps


- On a day when a stock also has a `T0` or block-deal row, the server can return that row in place of `EQ`. Those dates are left empty. `RELIANCE` has 3 such dates in 2025 and 2026.
- The symbol list holds stocks in today's feed, so delisted stocks are absent from history.

## Rules

- Re-running is safe: documents are upserted on `symbol` + `date`, and a stored value is never replaced by null.
- A failed symbol or batch is reported, the rest continue, and the command exits with status 1.
- A quote is stored under the date the server returns, not the date the command ran.

## Removed

The CSV script, its tests and its plan are removed. `data/` (six sample CSVs) is deleted.

## Left to the builder

Module split inside `src/`, retry and backoff values, progress output.
