# NSE Weekly Volume Momentum research

The selected setup ranks the combined universe over 18 months and reselects five stocks every six months. It requires 1.25× relative volume on entry and adds a 2× high-volume up-week profit exit to the weekly EMA exits. See the [strategy rules and backtest command](../README.md).

## What held up

Twelve overlapping starts from February 2024 through January 2025 ended on 24 December 2026. The table uses the historical ₹20 price floor and 0.20% cost per side.

| Exit | Median closed trades | Median win rate | Median CAGR | Median drawdown |
|---|---:|---:|---:|---:|
| Original EMA exit | 20 | 42.02% | 8.96% | 18.28% |
| **2× volume profit exit** | **26.5** | **53.51%** | **10.30%** | **18.52%** |
| 3× volume profit exit | 23 | 47.49% | 11.53% | 15.87% |
| Low-volume down-week exit | 27 | 57.98% | 8.73% | 15.44% |

The 2× exit improved win rate in all 12 starts and CAGR in 8 versus the original EMA exit. With the latest-price screen it returned a 52.59% median win rate and 9.12% CAGR. At 0.50% cost per side with the historical floor, those figures were 50.00% and 8.79%.

- The 1.25× weekly entry filter had the highest median one-year return in the combined entry-filter comparison across 23 overlapping windows.
- The best daily pullback by win rate showed 58.57% across a median of six closed trades and earned 3.23% median CAGR.
- The market-regime tests used four reselection cycles. They did not establish a significant improvement, and the selected strategy uses no regime filter.

The [reference run and Microcap comparison](reference-results.md) show how much results depended on the start date. All tests reused the same historical tape. Historical membership is reconstructed, some delisted histories are absent, and fills assume execution at reported opens.
