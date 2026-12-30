# NSE Weekly Volume Momentum execution

A local Streamlit app for the [NSE Weekly Volume Momentum strategy](../strategies/nse_weekly_volume_momentum/README.md). It reads market data from MongoDB, renders entry and exit signals, and records actual fills entered by the user. This app has no broker integration.

## Start

Run from the repository root with MongoDB available.

```bash
.env/bin/python -m pip install -r src/execution/requirements.txt
.env/bin/python -m execution.ledger
.env/bin/python -m streamlit run src/execution/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

The app uses `MONGO_URI` and always connects to `stock-data` for market data and the trade ledger. The initialization command is safe to rerun, and the app also checks the ledger and views when it starts. The server is intended for local use and has no authentication.

## Record and manage trades

The home screen has **Strategies**, **Open trades**, and **Trade history** tabs. Select **View opportunities** on **NSE Weekly Volume Momentum** to scan its basket. Use **Back to homepage** to manage open fills or view closed trades.

- **Opportunities** displays the five selected stocks and their last completed weekly signal. A buy signal requires the weekly EMA stack, a close above EMA10 and relative volume above 1.25×. The form records the actual fill date, price and whole-share quantity. Strategy entries require a price above ₹20. Entry statuses use green for ready, amber for waiting, blue for already held, gray for missing quotes, and red for prices at or below ₹20.
- **Open trades** shows the latest recorded price date, each position's gross mark-to-market P&L and the pending exit status. Import a fill for an existing position by its exact NSE symbol. Correct the buying date, price or quantity in the trade card. Record a full exit using the actual sell date and price.
- **Trade history** shows closed fills, gross P&L and a CSV export. P&L excludes commissions, taxes and separately credited distributions.

The scanner uses the original February/August reset schedule and ranks historical eligible members using 18 months of plain weekly EMA21 strategy returns. It uses the last calendar week that has reached Sunday and shows when that weekly candle is unavailable. It displays the actual quote date. Refresh after the database ingests new bars. If today's data is unavailable, use the displayed completed-week date to identify the signal. Older exit triggers remain visible until a position is closed. The exit scan uses adjusted OHLCV and evaluates the same weekly EMA21, EMA10 after a 25% peak gain, and profitable 2× volume rules as the backtest. Every outstanding position is also due for exit at the next scheduled reselection, even when its stock remains in the basket.

The [pinned membership archive](../utils/backtesting/data/README.md) covers cutoffs through 24 December 2026. The current basket stays in effect until the next reset. A new basket beyond the archive requires a full effective-dated `date,stockId,universe` CSV. Set `EXECUTION_MEMBERSHIP` to its local path and `EXECUTION_MEMBERSHIP_THROUGH` to the last date the file is known to cover. Existing trades remain editable, and exit rules can still be evaluated, if a new basket cannot be ranked.

## Collections in stock-data

| Name | Purpose |
|---|---|
| `ExecutionTrades` | Authoritative trade documents, including open and closed fills |
| `ExecutionOpenTrades` | View of open trade records |
| `ExecutionHoldings` | View of open holdings, quantity and deployed capital |
| `ExecutionTradeHistory` | View of closed trade records |

Prices are stored as Decimal128. A partial unique index allows one open trade per stock per strategy. Version checks protect edits from stale updates. Recording a sale changes the same document from open to closed, so the open and history views reflect the same update.


Implementation references [Streamlit forms](https://docs.streamlit.io/develop/concepts/architecture/forms) · [MongoDB views](https://www.mongodb.com/docs/manual/core/views/) · [MongoDB single-document atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/).
