# Staggered C6

Monthly paper planner starting January 2027. It reads StockPriceDaily through
utils.mongo or an existing market snapshot. It never writes to MongoDB or
submits broker orders. It does not change the weekly execution basket.

## January start

From the repo root, after setup and the stock data fetch, keep your input and
output files under the ignored .cache directory. Supply a Nifty 500 CSV valid at
the December close with 500 distinct symbols (NSE Symbol column or symbol).
A dated CSV may contain multiple complete snapshots with date, universe and
symbol. The newest applicable snapshot must be in the signal month. Verify
undated CSVs yourself. Do not use the pinned October 2026 membership for January.

```sh
.env/bin/python -m pip install -r src/strategies/staggered_c6/requirements.txt
.env/bin/python -m strategies.staggered_c6 \
  --as-of 2026-12-31 --members .cache/nifty500-dec.csv \
  --output .cache/c6/jan-preview
```

Run after the final NSE session of the month. Check that the database has
complete session coverage first. Preview uses closing prices only and writes
plan.json. The ranked leaders and the estimated net changes are separate.
Review both the share counts and the consolidated portfolio weights.

After importing the first January session, rerun with its actual date as
--execute-on. For example, if the first observed session is 1 January, use

```sh
.env/bin/python -m strategies.staggered_c6 \
  --as-of 2026-12-31 --members .cache/nifty500-dec.csv \
  --execute-on 2027-01-01 --output .cache/c6/2027-01
```

This simulates that session's raw opening prices and writes plan.json and
state.json. Use a fresh directory per invocation. For February add
`--state .cache/c6/2027-01/state.json` and use the last January session, the
January member list and a new output directory. Continue in order. Save the
paper states privately. They are simulated fills and must not be substituted
for a real account ledger. To use offline data add `--snapshot PATH` pointing
at a directory containing prices.parquet from utils.market_data.

## Rules

- Rank by adjusted close / adjusted close ten months ago minus one. Require
  eleven consecutive month-end prices for new selections, and a close strictly
  above the average of the last eight closes. Break ties on stable stockId.
- Deposit INR 30,000 once each month. Combine with the same calendar batch's
  existing market value and cash. Split among the three best eligible names.
  On other batches replace only trend failures and refill vacant slots using
  the latest ranking. Keep survivors at their existing quantities, even if
  their ranks have fallen. No market gate, cooldown or portfolio cap.
- Hold whole shares. Unaffordable and empty slots carry cash. Residual cash
  stays in its slot until replacement or reset. State amounts are in paise.
  Allow 20 basis points per side by default (--cost-bps). Costs are reserved
  on changes within each batch before netting orders across batches. Opposing
  orders can therefore leave a conservative cash estimate.
- Prices are keyed by stockId. Use close times adjFactor for signals and adjust
  held share counts for changes in the factor since the last execution.
  Manually reconcile fractional corporate actions, mergers and delistings.
  Missing held history, missing quotes and single-price execution sessions
  with pending orders stop the run for review. No partial fills or automated
  retries. The first session check uses observed data, not an exchange calendar.
- All batches may own the same stock. A three-name list does not ensure a
  diversified portfolio. Cash earns zero. Taxes and dividends are excluded.

Run `.env/bin/python -m unittest strategies.staggered_c6.test_strategy` from the root.
