# Staggered Monthly Momentum

Monthly paper planner starting January 2027. It reads `IndexConstituentsMonthly`
and `StockPriceDaily` from MongoDB. The CLI also accepts a verified constituent
CSV and an existing market snapshot for offline runs.

Use the [Streamlit execution workspace](../../execution/README.md#staggered-monthly-momentum-paper-planner)
or run the commands below. Both use the same `plan.json` and `state.json` formats.

## January start

From the repo root, after setup and the stock data fetch, import the
[monthly Nifty 500 snapshot](../../../README.md#monthly-nifty-index-constituents)
for the December close. The strategy ranks members in the EQ, BE and BZ
series. The snapshot retains the complete official list.

```sh
.env/bin/python -m pip install -r src/strategies/staggered_monthly_momentum/requirements.txt
.env/bin/python -m strategies.staggered_monthly_momentum \
  --as-of 2026-12-31 \
  --output .cache/staggered-monthly-momentum/jan-preview
```

Run after the final NSE session of the month. Check that the database has
complete session coverage first. Preview uses closing prices only and writes
plan.json. The ranked leaders and the estimated net changes are separate.
Review both the share counts and the consolidated portfolio weights.

Use `--contribution AMOUNT` to set the amount in rupees for a CLI run.
`--contribution 0` rebalances without adding cash. The Streamlit contribution
input and skip checkbox use the same behavior.

After importing the first January session, rerun with its actual date as
--execute-on. For example, if the first observed session is 1 January, use

```sh
.env/bin/python -m strategies.staggered_monthly_momentum \
  --as-of 2026-12-31 \
  --execute-on 2027-01-01 --output .cache/staggered-monthly-momentum/2027-01
```

This simulates that session's raw opening prices and writes plan.json and
state.json. Use a fresh directory per invocation. For February add
`--state .cache/staggered-monthly-momentum/2027-01/state.json` and use the last January session, the
January member list and a new output directory. Continue in order. Save the
paper states privately. They are simulated fills and must not be substituted
for a real account ledger. To use offline data add `--snapshot PATH` pointing
at a directory containing prices.parquet from utils.market_data and
`--members PATH` to use a verified constituent CSV. A dated CSV can contain
multiple complete snapshots with date, universe and symbol. The selected CSV
snapshot must be from the signal month. Include the NSE Series column to apply
the same equity filter as the MongoDB snapshot.

Paper states created before the rename can be used as previous-month inputs.
In Streamlit, **Execute** saves the entered batch-level fills in MongoDB and
automatically carries the paper state into the next month's planning run.
Manual execution can use the signal close for estimates before opening prices
arrive. The entered fill prices determine cash and recorded trade amounts.
An override can use any unique NSE symbol with an execution-session quote or
a signal-close quote.
Fill prices and quantities determine the remaining cash. In the anniversary
batch, the contribution and sale proceeds are available across that batch's
three slots. Other batches continue to use each slot's own cash.

## Rules

- Rank by adjusted close / adjusted close ten months ago minus one. Require
  eleven consecutive month-end prices for new selections, and a close strictly
  above the average of the last eight closes. Break ties on stable stockId.
- Set the monthly contribution, which defaults to INR 30,000. Combine it with the same calendar batch's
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

Run `.env/bin/python -m unittest strategies.staggered_monthly_momentum.test_strategy` from the root.
