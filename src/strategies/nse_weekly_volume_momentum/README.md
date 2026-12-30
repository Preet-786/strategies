# NSE Weekly Volume Momentum

This package runs the selected strategy against historical data. Shared price readers and the simulation engine live in [utils](../../utils/). The strategy preset lives in [strategy.py](strategy.py). The [research index](research/README.md) records the tested alternatives and links to their full result files.

## Rules

1. Rank historical members of the combined Nifty 500, Midcap 150, Smallcap 250 and Microcap 250 universe. Count each stock once. Use net returns over the past 18 months from the plain weekly EMA21 strategy. Select the top five every six months. Reset each allocation to one fifth of portfolio equity and leave unused cash idle.
2. Enter after a completed weekly close above EMA10, with EMA10 above EMA21 and EMA21 above EMA50. The signal week's volume must exceed 1.25 times the mean of the previous 20 weeks. The ₹20 floor is strict. The default checks the raw selection close and raw entry open.
3. Sell after a completed weekly close below EMA21. Once the highest traded price since entry has reached 125% of the actual entry fill, also sell below EMA10. Sell on a weekly close above both the entry fill and the previous weekly close if volume exceeds twice the previous 20-week mean.
4. Fill at the next available opening price. Allow later re-entry on a fresh qualifying week. Sell remaining holdings at reselection. Mark open holdings at the last available close at the end. The backtest charges 0.20% per side by default.

The exit overlays and entry volume filter apply to forward trades. Ranking uses the weekly EMA baseline, including an estimated closing transaction for an unfinished ranking trade.

## Run from the repository root

```bash
.env/bin/python -m pip install -r src/strategies/nse_weekly_volume_momentum/requirements.txt
.env/bin/python -m strategies.nse_weekly_volume_momentum --output /tmp/combined-750-run
```

The default dates are February 2024 through 24 December 2026. The first fill date in the reference study is 5 February 2024. Use `--start` and `--end` for alternate periods, `--price-filter latest` to reproduce the final-price research variant, or `--cost 0.005` for a 0.50% cost per side. Output must be a new directory.

MongoDB connections use the shared `MONGO_URI` and `MONGO_DB` configuration. The runner reads prices into a Parquet snapshot under `.cache/market_data`. Use `--snapshot /absolute/path/to/snapshot` to replay an existing snapshot without a database connection. The package checks its file hashes. Use `--refresh` to rebuild the database cache. The [pinned membership archive](../../utils/backtesting/data/README.md) covers 31 December 2023 through 24 December 2026. For later research, supply `--membership` with complete effective-dated `date,stockId,universe` snapshots for `COMBINED` covering the requested period. The archive and price history may omit delisted stocks.

Each run exports settings, input hashes, portfolio metrics, annual returns, selected stocks with entry counts, the equity curve, orders, trades and daily positions. Closed-trade statistics exclude positions still open. Portfolio returns include marked holdings. The simulator assumes fills can occur at the recorded open and does not model circuit constraints or taxes.

