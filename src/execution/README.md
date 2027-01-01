# Strategy execution workspace

A local Streamlit app for [NSE Weekly Volume Momentum](../strategies/nse_weekly_volume_momentum/README.md) and [Staggered Monthly Momentum](../strategies/staggered_monthly_momentum/README.md). The weekly strategy provides entry and exit signals and lets you record actual fills. Staggered Monthly Momentum provides monthly previews and simulated fills.

## Start

Run from the repository root with MongoDB available.

```bash
.env/bin/python -m pip install -r src/execution/requirements.txt
.env/bin/python -m execution.ledger
.env/bin/python -m streamlit run src/execution/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

The weekly workspace uses `MONGO_URI` and connects to `stock-data` for market data and the trade ledger. The initialization command is safe to rerun, and the app also checks the ledger and views when it starts. The server is intended for local use and has no authentication.

## Staggered Monthly Momentum paper planner

1. On **Strategies**, open the **Staggered Monthly Momentum** paper planner and choose the last completed NSE session of the signal month. For the January 2027 start, choose December 31, 2026. **Fetch latest Nifty 500** downloads the live list and saves it to [MongoDB](../../README.md#monthly-nifty-index-constituents) if the latest snapshot is missing or more than 25 days old. The planner uses a snapshot from the signal month dated on or before the signal session, up to 25 days earlier.
2. Enter your **Monthly contribution**, or select **Skip this month's contribution** to rebalance with ₹0 in new funds. Leave **Execution session** blank and click **Run planner** to preview at signal-day closes.
3. Select the next month's first trading session and click **Run planner**. Use **Execute** to enter or override the buy symbol, quantity and actual price. Enter the sell quantity and price when reducing or replacing a holding. Set an unfilled trade's quantity to zero. Before the execution-session prices arrive, estimates use the signal close. **Simulate at session open** is available once the required opening prices are imported.
4. **Execute** saves the fills, cash and holdings in MongoDB. The next month's planner loads that saved portfolio automatically. Use **View saved paper executions** to review a saved month or download its `plan.json` and `state.json`. An existing state file can start a new portfolio. Opening-price simulations can be downloaded for use in the CLI.

The planner reads membership and prices from MongoDB by default, using `MONGO_DB` if set and `stock-data` otherwise. It ranks constituents in the equity price feed's EQ, BE and BZ series. To use a local price snapshot, enter the directory containing `prices.parquet` under **Data source and trading costs**. The planner still loads index membership from MongoDB. Check the price coverage before running, especially around holidays and month-end. Keep the paper state files private and use them only for the paper planner.

## Record and manage weekly trades

The home screen has **Strategies**, **Holdings**, **Open trades**, and **Trade history** tabs. **Holdings** identifies the strategy and record type for each position. Select **View opportunities** on **NSE Weekly Volume Momentum** to scan its basket. Use **Back to homepage** to manage open fills or view closed trades.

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
| `ExecutionPaperPortfolios` | Current paper holdings, cash and monthly execution history, keyed by strategy ID in the planner database |

Prices are stored as Decimal128. A partial unique index allows one open trade per stock per strategy. Version checks protect edits from stale updates. Recording a sale changes the same document from open to closed, so the open and history views reflect the same update.


Implementation references [Streamlit forms](https://docs.streamlit.io/develop/concepts/architecture/forms) · [MongoDB views](https://www.mongodb.com/docs/manual/core/views/) · [MongoDB single-document atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/).
