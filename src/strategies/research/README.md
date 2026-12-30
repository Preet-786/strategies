# Swing and momentum research

Folders: [swing](swing/) (dip buying and [candlestick patterns](swing/candlestick/README.md)), [momentum](momentum/) (breakout, momentum dip and [market regime](momentum/market_regime/README.md)) and `common/` (shared backtest).

Eight long-only daily setups on historical members of the combined 750 (Nifty 500, Midcap 150, Smallcap 250, Microcap 250), January 2024 to 24 December 2026.

## Result

- **Highest win rate:** Bollinger reversion, 65%, holding about 14 sessions.
- **Return per trade is thin.** The best setup makes under 1% per trade after 0.4% round-trip cost, or about 1.5% with the high-volume filter.
- **No setup is ready to trade.** Top-n results swing widely with the settings.

Filters, exits and index-by-index results, with every return metric, are in [IMPROVEMENTS.md](IMPROVEMENTS.md).

## Additional swing test

[Gap-down recovery](swing/gap_down_recovery/README.md) won 47.7% of 969 trades. High signal-day volume reduced its win rate to 42.9%.

## Every signal

"Control" uses the same exit but buys on any uptrend day, so it shows what the exit alone produces. Its holds are often shorter, so compare average trade as well as win rate.

| Strategy | Expected win rate | Win rate | Win rate, high volume | Control win rate | Avg trade | Avg trade, high volume | Control avg trade | Sessions held |
|---|---|---|---|---|---|---|---|---|
| [RSI(2) reversion](swing/rsi2_reversion/README.md) | 60-70% | 58.5% | 59.7% | 48.0% | 0.12% | 0.37% | -0.30% | 4 |
| [Cumulative RSI](swing/cumulative_rsi/README.md) | 62-72% | 60.4% | 62.1% | 52.7% | 0.17% | 0.44% | -0.25% | 5 |
| [Internal bar strength](swing/ibs_reversion/README.md) | 58-68% | 57.0% | 55.5% | 58.6% | -0.11% | -0.12% | -0.22% | 5 |
| [Double seven](swing/double_seven/README.md) | 60-70% | 62.5% | 62.7% | 61.7% | 0.40% | 0.89% | -0.14% | 9 |
| [Bollinger reversion](swing/bollinger_reversion/README.md) | 55-65% | 65.1% | 65.5% | 44.8% | 0.87% | 1.49% | -0.29% | 14 |
| [Three down closes](swing/down_streak/README.md) | 55-65% | 57.9% | 60.0% | 48.0% | 0.00% | 0.31% | -0.30% | 4 |
| [Momentum dip, 8% target](momentum/momentum_dip/README.md) | 55-65% | 58.0% | 56.5% | 57.6% | -0.31% | -0.54% | -0.34% | 11 |
| [Breakout, 6% target](momentum/breakout_target/README.md) | 55-65% | 62.3% | 62.5% | 62.8% | -0.50% | -0.54% | -0.46% | 11 |

## Volume

- A signal-day volume above 1.5x the 20-day average raised the average trade in the RSI, Bollinger, double seven and down-close setups. It moved win rate by 2 points at most.
- It did not help the internal bar strength, momentum dip or breakout setups.
- The gain came mostly from 2024. It is not consistent in 2025 and 2026.
- Low volume (below the average) changed little.

## Top n, ranked by win rate or by return

Any-volume runs, n of 5, 10 or 20, reselected every 3 or 6 months (six settings per row).

| Strategy | Ranked by | Median win rate | Median CAGR | Worst CAGR | Best CAGR | Median max DD |
|---|---|---|---|---|---|---|
| RSI(2) reversion | Return | 63.4% | 7.4% | 3.8% | 9.2% | 7.4% |
| RSI(2) reversion | Win rate | 59.9% | -1.0% | -2.3% | 2.8% | 10.6% |
| Cumulative RSI | Return | 60.8% | 1.1% | 0.6% | 3.3% | 8.2% |
| Cumulative RSI | Win rate | 60.9% | -2.0% | -3.4% | -0.3% | 13.1% |
| Internal bar strength | Return | 56.7% | -2.9% | -5.7% | -0.3% | 25.3% |
| Internal bar strength | Win rate | 57.9% | 1.8% | -4.5% | 2.7% | 14.4% |
| Double seven | Return | 64.3% | 8.9% | 5.6% | 20.1% | 14.4% |
| Double seven | Win rate | 65.8% | 4.0% | 1.6% | 10.8% | 16.0% |
| Bollinger reversion | Return | 68.7% | 2.9% | 2.0% | 5.1% | 7.8% |
| Bollinger reversion | Win rate | 65.6% | 1.7% | 0.3% | 4.0% | 8.2% |
| Three down closes | Return | 62.8% | 4.7% | 2.5% | 10.0% | 7.3% |
| Three down closes | Win rate | 55.4% | -3.0% | -7.4% | -2.2% | 17.4% |
| Momentum dip, 8% target | Return | 54.2% | -4.5% | -6.1% | -2.4% | 16.5% |
| Momentum dip, 8% target | Win rate | 55.7% | -3.8% | -9.7% | -0.8% | 16.1% |
| Breakout, 6% target | Return | 62.8% | -4.0% | -5.3% | -2.4% | 18.8% |
| Breakout, 6% target | Win rate | 69.9% | 0.7% | -1.3% | 3.0% | 9.2% |

- Picking stocks by their past win rate did not raise the next period's win rate by much.
- Double seven ranked by return looks best, but it mostly loses money with a 6-month ranking window. Across 16 settings per size its median CAGR is 8% (top 5) and 6% (top 10), falling to 3% and 2% at 0.4% cost per side. See `swing/double_seven/results/robustness.csv`, built by `python -m strategies.research.swing.double_seven.robustness`.
- NIFTY 500 made 6.8% a year over the same period.

## Limits

- Three years, one market cycle, and many variants tried on the same data. The best rows are flattered by selection.
- Demergers are not price-adjusted and create a few false losses of 40% to 98%.
- Delisted stocks are missing, which flatters mean-reversion setups in particular.
- Fills assume the next open. No circuit limits, liquidity limits or taxes.
- Earlier daily setups are in the top-level `research/` folder.

## Run

```bash
.env/bin/python -m strategies.research.common.run
.env/bin/python -m strategies.research.common.report
```
