# Market regime from index data

January 2024 to 24 December 2026. A regime is read from an index's completed week and acts from the next week's open.

- **30-week trend:** bull when the close is above a rising 30-week average, bear when below a falling one, otherwise neutral.
- **Above SMA200 / SMA50:** bull when the daily close at week end is above that average, otherwise bear.

## Verdict

- **Weekly momentum strategy:** no regime setting raised the median CAGR by more than 0.2 points. Most lowered it. Several lowered drawdown, mainly by holding more cash.
- **Swing setups:** a regime filter from each index's own data reduced losses on average, but they stayed negative. It did not help in 2024, and it hurt Midcap 150.
- Regime switches are few over three years, so these results rest on a handful of market episodes.

## Weekly momentum strategy

Medians over 12 start months, February 2024 to January 2025. The last two columns compare each start with the same start without a filter.

| Regime index | Definition | Action | Trades | Win rate | Avg return/trade | Avg win | Avg loss | Days held | Total return | CAGR | Max DD | Sharpe | Money invested | Rs 10 lakh became | Starts with higher CAGR | Starts with lower DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| None | - | No filter | 26.5 | 53.5% | 3.81% | 18.7% | -12.4% | 43.2 | 25.3% | 10.3% | 18.5% | 0.77 | 31.5% | 12.53 lakh | 0 of 12 | 0 of 12 |
| Nifty 500 | 30-week trend | No new buys in bear | 22.0 | 50.0% | 2.76% | 18.6% | -12.7% | 45.2 | 13.9% | 5.4% | 17.2% | 0.46 | 29.0% | 11.39 lakh | 2 of 12 | 6 of 12 |
| Nifty 500 | 30-week trend | New buys only in bull | 16.0 | 45.2% | 0.31% | 16.3% | -11.7% | 41.6 | 4.6% | 2.1% | 15.4% | 0.31 | 19.6% | 10.46 lakh | 0 of 12 | 8 of 12 |
| Nifty 500 | 30-week trend | Sell all in bear | 24.5 | 45.3% | 0.08% | 15.4% | -11.0% | 37.3 | 2.2% | 0.8% | 17.0% | 0.13 | 24.4% | 10.22 lakh | 0 of 12 | 6 of 12 |
| Nifty 500 | 30-week trend | Half size neutral, sell all in bear | 27.0 | 47.4% | 0.41% | 14.2% | -10.6% | 39.1 | 1.0% | 0.3% | 14.1% | 0.09 | 20.4% | 10.10 lakh | 0 of 12 | 9 of 12 |
| Nifty 500 | above SMA200 | No new buys in bear | 21.5 | 51.2% | 2.76% | 18.6% | -12.7% | 45.3 | 13.5% | 5.7% | 17.2% | 0.48 | 28.7% | 11.35 lakh | 2 of 12 | 7 of 12 |
| Nifty 500 | above SMA200 | Sell all in bear | 24.5 | 44.7% | 0.12% | 13.3% | -10.1% | 34.2 | 2.5% | 1.1% | 15.8% | 0.17 | 22.1% | 10.25 lakh | 0 of 12 | 9 of 12 |
| Nifty 500 | above SMA50 | No new buys in bear | 21.0 | 55.3% | 3.40% | 18.5% | -12.1% | 43.7 | 16.3% | 7.0% | 15.2% | 0.63 | 25.2% | 11.63 lakh | 4 of 12 | 9 of 12 |
| Nifty 500 | above SMA50 | Sell all in bear | 24.5 | 50.9% | 1.33% | 11.3% | -8.8% | 28.7 | 3.9% | 1.8% | 12.5% | 0.26 | 17.6% | 10.39 lakh | 4 of 12 | 8 of 12 |
| Midcap 150 | 30-week trend | No new buys in bear | 23.5 | 52.1% | 3.37% | 18.1% | -12.1% | 43.4 | 22.7% | 8.2% | 18.1% | 0.63 | 30.7% | 12.27 lakh | 2 of 12 | 4 of 12 |
| Midcap 150 | 30-week trend | New buys only in bull | 21.0 | 52.8% | 3.15% | 17.6% | -12.3% | 43.1 | 18.6% | 7.6% | 14.8% | 0.67 | 26.1% | 11.86 lakh | 4 of 12 | 8 of 12 |
| Midcap 150 | 30-week trend | Sell all in bear | 25.0 | 47.7% | 1.62% | 17.7% | -11.5% | 41.1 | 15.6% | 7.1% | 17.0% | 0.56 | 29.0% | 11.56 lakh | 2 of 12 | 6 of 12 |
| Midcap 150 | 30-week trend | Half size neutral, sell all in bear | 28.5 | 49.1% | 2.89% | 18.5% | -11.2% | 41.7 | 15.5% | 6.3% | 14.4% | 0.64 | 24.7% | 11.55 lakh | 4 of 12 | 8 of 12 |
| Midcap 150 | above SMA200 | No new buys in bear | 22.5 | 53.3% | 3.66% | 18.1% | -11.8% | 44.1 | 22.8% | 9.1% | 18.1% | 0.68 | 29.9% | 12.28 lakh | 4 of 12 | 5 of 12 |
| Midcap 150 | above SMA200 | Sell all in bear | 25.0 | 54.6% | 2.73% | 15.3% | -11.5% | 39.3 | 12.1% | 4.9% | 15.1% | 0.53 | 25.5% | 11.21 lakh | 4 of 12 | 9 of 12 |
| Midcap 150 | above SMA50 | No new buys in bear | 22.5 | 55.7% | 4.16% | 18.8% | -12.0% | 44.3 | 22.4% | 9.2% | 15.2% | 0.80 | 27.3% | 12.24 lakh | 5 of 12 | 10 of 12 |
| Midcap 150 | above SMA50 | Sell all in bear | 25.0 | 51.3% | 1.95% | 12.5% | -9.3% | 31.7 | 7.2% | 2.9% | 13.7% | 0.38 | 20.1% | 10.72 lakh | 4 of 12 | 8 of 12 |
| Smallcap 250 | 30-week trend | No new buys in bear | 23.0 | 47.8% | 1.38% | 17.7% | -12.3% | 41.2 | 15.0% | 6.6% | 18.1% | 0.56 | 28.6% | 11.50 lakh | 2 of 12 | 4 of 12 |
| Smallcap 250 | 30-week trend | New buys only in bull | 15.5 | 40.8% | -1.41% | 17.8% | -13.0% | 42.6 | 7.7% | 3.3% | 17.5% | 0.33 | 19.9% | 10.77 lakh | 0 of 12 | 5 of 12 |
| Smallcap 250 | 30-week trend | Sell all in bear | 23.0 | 47.8% | 2.63% | 17.7% | -11.1% | 40.9 | 17.2% | 7.7% | 15.5% | 0.66 | 28.3% | 11.72 lakh | 4 of 12 | 9 of 12 |
| Smallcap 250 | 30-week trend | Half size neutral, sell all in bear | 29.0 | 52.0% | 2.99% | 16.1% | -11.0% | 41.1 | 12.2% | 5.7% | 12.8% | 0.62 | 20.8% | 11.22 lakh | 4 of 12 | 11 of 12 |
| Smallcap 250 | above SMA200 | No new buys in bear | 21.5 | 51.2% | 1.83% | 18.0% | -12.5% | 41.6 | 18.1% | 7.9% | 17.4% | 0.64 | 27.6% | 11.81 lakh | 0 of 12 | 9 of 12 |
| Smallcap 250 | above SMA200 | Sell all in bear | 23.0 | 58.7% | 2.99% | 14.9% | -12.3% | 39.9 | 14.9% | 6.2% | 13.7% | 0.56 | 24.2% | 11.49 lakh | 4 of 12 | 11 of 12 |
| Smallcap 250 | above SMA50 | No new buys in bear | 21.5 | 54.0% | 4.31% | 19.2% | -11.8% | 46.3 | 25.2% | 10.5% | 15.2% | 0.82 | 26.6% | 12.52 lakh | 5 of 12 | 11 of 12 |
| Smallcap 250 | above SMA50 | Sell all in bear | 23.5 | 54.8% | 4.14% | 14.8% | -9.3% | 32.3 | 17.7% | 6.9% | 12.2% | 0.75 | 16.8% | 11.77 lakh | 4 of 12 | 10 of 12 |
| Microcap 250 | 30-week trend | No new buys in bear | 23.0 | 47.8% | 1.36% | 17.7% | -12.6% | 40.9 | 15.0% | 6.6% | 18.1% | 0.56 | 28.8% | 11.50 lakh | 2 of 12 | 4 of 12 |
| Microcap 250 | 30-week trend | New buys only in bull | 15.5 | 44.4% | -0.49% | 17.6% | -12.4% | 40.1 | 13.5% | 5.0% | 17.1% | 0.47 | 19.3% | 11.35 lakh | 0 of 12 | 7 of 12 |
| Microcap 250 | 30-week trend | Sell all in bear | 23.0 | 52.3% | 2.46% | 16.6% | -12.0% | 39.9 | 17.8% | 8.0% | 15.8% | 0.65 | 28.2% | 11.78 lakh | 4 of 12 | 9 of 12 |
| Microcap 250 | 30-week trend | Half size neutral, sell all in bear | 27.0 | 55.8% | 2.83% | 15.1% | -11.7% | 40.7 | 13.8% | 5.8% | 12.4% | 0.66 | 20.8% | 11.38 lakh | 4 of 12 | 11 of 12 |
| Microcap 250 | above SMA200 | No new buys in bear | 21.5 | 50.0% | 1.62% | 18.3% | -12.8% | 42.7 | 19.4% | 8.5% | 17.5% | 0.65 | 27.4% | 11.94 lakh | 4 of 12 | 11 of 12 |
| Microcap 250 | above SMA200 | Sell all in bear | 22.5 | 56.8% | 2.58% | 14.5% | -11.0% | 34.0 | 22.4% | 10.2% | 14.7% | 0.82 | 22.1% | 12.24 lakh | 4 of 12 | 11 of 12 |
| Microcap 250 | above SMA50 | No new buys in bear | 22.5 | 51.2% | 3.11% | 18.6% | -12.2% | 43.4 | 23.2% | 8.8% | 18.0% | 0.71 | 27.0% | 12.32 lakh | 4 of 12 | 7 of 12 |
| Microcap 250 | above SMA50 | Sell all in bear | 24.5 | 56.0% | 4.50% | 15.7% | -9.7% | 32.6 | 20.2% | 8.0% | 14.3% | 0.92 | 18.2% | 12.02 lakh | 4 of 12 | 11 of 12 |

## Swing setups, filtered by their own index

### Portfolio total return by year, average of the five setups

| Index | Filter | 2024 | 2025 | 2026 | 2024-26 |
|---|---|---|---|---|---|
| Nifty 500 | no filter | 5.6% | -13.1% | -13.8% | -20.6% |
| Nifty 500 | 30-week bull | 0.5% | 1.2% | -8.8% | -7.6% |
| Nifty 500 | above SMA200 | 5.6% | -5.3% | -15.8% | -13.6% |
| Nifty 500 | above SMA50 | 1.3% | -10.4% | -6.2% | -13.5% |
| Midcap 150 | no filter | 0.6% | -7.1% | -5.5% | -11.4% |
| Midcap 150 | 30-week bull | -2.5% | -12.5% | -6.2% | -20.1% |
| Midcap 150 | above SMA200 | 0.6% | -11.4% | -6.6% | -16.4% |
| Midcap 150 | above SMA50 | -4.0% | -8.7% | -2.3% | -14.7% |
| Smallcap 250 | no filter | 0.8% | -16.2% | -0.8% | -15.4% |
| Smallcap 250 | 30-week bull | -3.4% | -7.6% | -4.4% | -12.6% |
| Smallcap 250 | above SMA200 | 0.8% | -9.8% | -4.9% | -9.9% |
| Smallcap 250 | above SMA50 | -6.1% | -15.3% | 0.8% | -17.9% |
| Microcap 250 | no filter | 10.7% | -18.6% | -2.1% | -11.7% |
| Microcap 250 | 30-week bull | 10.7% | -12.6% | -3.1% | -5.3% |
| Microcap 250 | above SMA200 | 10.7% | -19.6% | 4.6% | -6.1% |
| Microcap 250 | above SMA50 | 6.1% | -10.6% | 5.7% | 1.8% |

### Signals, 2024-26

| Index | Strategy | Filter | Signals | Win rate | Avg return/trade | Median | Avg win | Avg loss | Profit factor | Sessions held |
|---|---|---|---|---|---|---|---|---|---|---|
| Nifty 500 | Bollinger | no filter | 2652 | 65.0% | 0.74% | 2.25% | 4.9% | -6.9% | 1.31 | 13.45 |
| Nifty 500 | Bollinger | 30-week bull | 2028 | 67.4% | 1.20% | 2.44% | 4.9% | -6.3% | 1.58 | 13.05 |
| Nifty 500 | Bollinger | above SMA200 | 2193 | 65.9% | 0.87% | 2.33% | 4.8% | -6.8% | 1.38 | 13.36 |
| Nifty 500 | Bollinger | above SMA50 | 1709 | 66.8% | 0.95% | 2.31% | 4.8% | -6.9% | 1.42 | 13.22 |
| Nifty 500 | Double seven | no filter | 10504 | 63.3% | 0.38% | 1.37% | 3.7% | -5.4% | 1.19 | 9.18 |
| Nifty 500 | Double seven | 30-week bull | 7985 | 64.2% | 0.53% | 1.39% | 3.7% | -5.1% | 1.29 | 8.99 |
| Nifty 500 | Double seven | above SMA200 | 9075 | 63.9% | 0.41% | 1.35% | 3.6% | -5.3% | 1.22 | 9.11 |
| Nifty 500 | Double seven | above SMA50 | 8250 | 64.0% | 0.46% | 1.35% | 3.7% | -5.2% | 1.24 | 9.08 |
| Nifty 500 | RSI(2) | no filter | 9093 | 59.0% | 0.08% | 0.67% | 2.6% | -3.6% | 1.05 | 4.28 |
| Nifty 500 | RSI(2) | 30-week bull | 6912 | 59.4% | 0.15% | 0.68% | 2.6% | -3.4% | 1.11 | 4.27 |
| Nifty 500 | RSI(2) | above SMA200 | 7757 | 59.0% | 0.10% | 0.65% | 2.5% | -3.4% | 1.07 | 4.30 |
| Nifty 500 | RSI(2) | above SMA50 | 6702 | 59.1% | 0.13% | 0.66% | 2.6% | -3.4% | 1.09 | 4.25 |
| Nifty 500 | Cumulative RSI | no filter | 9216 | 60.4% | 0.10% | 0.77% | 2.6% | -3.8% | 1.07 | 4.93 |
| Nifty 500 | Cumulative RSI | 30-week bull | 7035 | 60.9% | 0.20% | 0.78% | 2.6% | -3.5% | 1.14 | 4.91 |
| Nifty 500 | Cumulative RSI | above SMA200 | 7883 | 60.6% | 0.13% | 0.75% | 2.6% | -3.6% | 1.09 | 4.95 |
| Nifty 500 | Cumulative RSI | above SMA50 | 6849 | 61.2% | 0.20% | 0.78% | 2.6% | -3.5% | 1.15 | 4.87 |
| Nifty 500 | Three down closes | no filter | 10325 | 58.2% | -0.00% | 0.55% | 2.5% | -3.4% | 1.00 | 4.11 |
| Nifty 500 | Three down closes | 30-week bull | 7816 | 58.1% | 0.05% | 0.53% | 2.4% | -3.3% | 1.04 | 4.13 |
| Nifty 500 | Three down closes | above SMA200 | 8866 | 58.2% | 0.02% | 0.54% | 2.4% | -3.3% | 1.01 | 4.13 |
| Nifty 500 | Three down closes | above SMA50 | 7798 | 58.7% | 0.08% | 0.57% | 2.4% | -3.3% | 1.06 | 4.08 |
| Midcap 150 | Bollinger | no filter | 810 | 65.2% | 0.70% | 2.11% | 4.6% | -6.7% | 1.30 | 13.36 |
| Midcap 150 | Bollinger | 30-week bull | 701 | 64.3% | 0.71% | 2.02% | 4.6% | -6.4% | 1.31 | 13.43 |
| Midcap 150 | Bollinger | above SMA200 | 721 | 64.4% | 0.64% | 2.02% | 4.6% | -6.5% | 1.28 | 13.52 |
| Midcap 150 | Bollinger | above SMA50 | 521 | 63.7% | 0.59% | 1.80% | 4.7% | -6.7% | 1.24 | 13.56 |
| Midcap 150 | Double seven | no filter | 3163 | 62.9% | 0.32% | 1.35% | 3.6% | -5.2% | 1.16 | 9.23 |
| Midcap 150 | Double seven | 30-week bull | 2772 | 62.4% | 0.25% | 1.26% | 3.5% | -5.2% | 1.13 | 9.30 |
| Midcap 150 | Double seven | above SMA200 | 2912 | 62.8% | 0.24% | 1.29% | 3.5% | -5.3% | 1.12 | 9.29 |
| Midcap 150 | Double seven | above SMA50 | 2450 | 63.4% | 0.32% | 1.32% | 3.5% | -5.3% | 1.17 | 9.22 |
| Midcap 150 | RSI(2) | no filter | 2712 | 59.3% | 0.06% | 0.70% | 2.5% | -3.5% | 1.04 | 4.26 |
| Midcap 150 | RSI(2) | 30-week bull | 2379 | 58.8% | 0.01% | 0.65% | 2.4% | -3.4% | 1.01 | 4.31 |
| Midcap 150 | RSI(2) | above SMA200 | 2500 | 59.3% | 0.04% | 0.66% | 2.4% | -3.4% | 1.03 | 4.30 |
| Midcap 150 | RSI(2) | above SMA50 | 1959 | 57.7% | -0.00% | 0.59% | 2.4% | -3.3% | 1.00 | 4.33 |
| Midcap 150 | Cumulative RSI | no filter | 2791 | 60.4% | 0.10% | 0.75% | 2.5% | -3.6% | 1.07 | 4.88 |
| Midcap 150 | Cumulative RSI | 30-week bull | 2446 | 60.1% | 0.07% | 0.73% | 2.5% | -3.5% | 1.05 | 4.94 |
| Midcap 150 | Cumulative RSI | above SMA200 | 2574 | 60.6% | 0.10% | 0.75% | 2.5% | -3.6% | 1.07 | 4.91 |
| Midcap 150 | Cumulative RSI | above SMA50 | 2030 | 61.2% | 0.15% | 0.78% | 2.4% | -3.5% | 1.11 | 4.88 |
| Midcap 150 | Three down closes | no filter | 3046 | 58.4% | -0.04% | 0.57% | 2.3% | -3.3% | 0.97 | 4.11 |
| Midcap 150 | Three down closes | 30-week bull | 2656 | 57.7% | -0.10% | 0.52% | 2.3% | -3.3% | 0.93 | 4.17 |
| Midcap 150 | Three down closes | above SMA200 | 2820 | 58.4% | -0.06% | 0.55% | 2.3% | -3.4% | 0.96 | 4.14 |
| Midcap 150 | Three down closes | above SMA50 | 2261 | 58.6% | -0.03% | 0.57% | 2.3% | -3.3% | 0.98 | 4.12 |
| Smallcap 250 | Bollinger | no filter | 1246 | 64.0% | 0.86% | 2.61% | 5.5% | -7.5% | 1.32 | 13.64 |
| Smallcap 250 | Bollinger | 30-week bull | 909 | 65.1% | 1.10% | 2.79% | 5.6% | -7.3% | 1.43 | 13.50 |
| Smallcap 250 | Bollinger | above SMA200 | 1123 | 64.3% | 1.02% | 2.66% | 5.5% | -7.1% | 1.40 | 13.60 |
| Smallcap 250 | Bollinger | above SMA50 | 868 | 64.9% | 1.12% | 2.78% | 5.7% | -7.4% | 1.43 | 13.42 |
| Smallcap 250 | Double seven | no filter | 5025 | 62.8% | 0.37% | 1.47% | 4.2% | -6.1% | 1.17 | 9.32 |
| Smallcap 250 | Double seven | 30-week bull | 3725 | 62.6% | 0.43% | 1.45% | 4.2% | -5.9% | 1.19 | 9.22 |
| Smallcap 250 | Double seven | above SMA200 | 4540 | 62.8% | 0.41% | 1.44% | 4.1% | -5.9% | 1.19 | 9.29 |
| Smallcap 250 | Double seven | above SMA50 | 3974 | 63.4% | 0.50% | 1.52% | 4.2% | -5.8% | 1.23 | 9.21 |
| Smallcap 250 | RSI(2) | no filter | 4413 | 58.4% | 0.08% | 0.76% | 3.0% | -4.0% | 1.05 | 4.36 |
| Smallcap 250 | RSI(2) | 30-week bull | 3255 | 58.1% | 0.12% | 0.73% | 3.0% | -3.9% | 1.07 | 4.34 |
| Smallcap 250 | RSI(2) | above SMA200 | 3967 | 58.7% | 0.13% | 0.76% | 2.9% | -3.8% | 1.08 | 4.35 |
| Smallcap 250 | RSI(2) | above SMA50 | 3315 | 58.5% | 0.17% | 0.76% | 3.0% | -3.8% | 1.11 | 4.34 |
| Smallcap 250 | Cumulative RSI | no filter | 4447 | 59.8% | 0.11% | 0.86% | 3.0% | -4.2% | 1.06 | 5.04 |
| Smallcap 250 | Cumulative RSI | 30-week bull | 3280 | 58.4% | 0.11% | 0.77% | 3.0% | -4.0% | 1.06 | 5.07 |
| Smallcap 250 | Cumulative RSI | above SMA200 | 3998 | 59.6% | 0.15% | 0.83% | 3.0% | -4.0% | 1.09 | 5.03 |
| Smallcap 250 | Cumulative RSI | above SMA50 | 3348 | 59.6% | 0.20% | 0.84% | 3.0% | -4.0% | 1.13 | 5.00 |
| Smallcap 250 | Three down closes | no filter | 5126 | 58.2% | 0.04% | 0.66% | 2.8% | -3.8% | 1.02 | 4.17 |
| Smallcap 250 | Three down closes | 30-week bull | 3766 | 58.0% | 0.10% | 0.64% | 2.8% | -3.7% | 1.06 | 4.16 |
| Smallcap 250 | Three down closes | above SMA200 | 4596 | 58.3% | 0.08% | 0.65% | 2.8% | -3.7% | 1.05 | 4.18 |
| Smallcap 250 | Three down closes | above SMA50 | 3828 | 57.8% | 0.10% | 0.65% | 2.8% | -3.7% | 1.07 | 4.20 |
| Microcap 250 | Bollinger | no filter | 1212 | 65.3% | 1.23% | 2.80% | 6.1% | -7.9% | 1.45 | 13.59 |
| Microcap 250 | Bollinger | 30-week bull | 891 | 65.3% | 1.27% | 2.96% | 6.2% | -8.0% | 1.46 | 13.85 |
| Microcap 250 | Bollinger | above SMA200 | 1082 | 65.7% | 1.32% | 2.89% | 6.1% | -7.8% | 1.49 | 13.64 |
| Microcap 250 | Bollinger | above SMA50 | 755 | 62.8% | 0.71% | 2.47% | 5.8% | -7.9% | 1.24 | 13.93 |
| Microcap 250 | Double seven | no filter | 4706 | 60.5% | 0.51% | 1.46% | 4.8% | -6.1% | 1.21 | 9.48 |
| Microcap 250 | Double seven | 30-week bull | 3493 | 60.4% | 0.54% | 1.44% | 4.8% | -6.0% | 1.23 | 9.49 |
| Microcap 250 | Double seven | above SMA200 | 4229 | 60.8% | 0.58% | 1.49% | 4.8% | -6.0% | 1.25 | 9.42 |
| Microcap 250 | Double seven | above SMA50 | 3584 | 61.8% | 0.73% | 1.57% | 4.8% | -5.8% | 1.33 | 9.36 |
| Microcap 250 | RSI(2) | no filter | 4125 | 57.5% | 0.24% | 0.66% | 3.3% | -3.9% | 1.14 | 4.36 |
| Microcap 250 | RSI(2) | 30-week bull | 3018 | 56.4% | 0.21% | 0.60% | 3.4% | -3.9% | 1.12 | 4.37 |
| Microcap 250 | RSI(2) | above SMA200 | 3701 | 57.1% | 0.25% | 0.62% | 3.3% | -3.8% | 1.15 | 4.35 |
| Microcap 250 | RSI(2) | above SMA50 | 2953 | 58.2% | 0.41% | 0.72% | 3.4% | -3.8% | 1.26 | 4.32 |
| Microcap 250 | Cumulative RSI | no filter | 4224 | 60.5% | 0.35% | 1.00% | 3.4% | -4.3% | 1.20 | 5.08 |
| Microcap 250 | Cumulative RSI | 30-week bull | 3088 | 59.4% | 0.32% | 0.91% | 3.4% | -4.2% | 1.19 | 5.14 |
| Microcap 250 | Cumulative RSI | above SMA200 | 3794 | 60.1% | 0.39% | 0.94% | 3.4% | -4.1% | 1.24 | 5.08 |
| Microcap 250 | Cumulative RSI | above SMA50 | 3027 | 61.2% | 0.53% | 1.09% | 3.4% | -4.1% | 1.34 | 5.02 |
| Microcap 250 | Three down closes | no filter | 4789 | 57.4% | 0.03% | 0.65% | 3.1% | -4.0% | 1.02 | 4.25 |
| Microcap 250 | Three down closes | 30-week bull | 3554 | 57.2% | 0.02% | 0.64% | 3.1% | -4.0% | 1.01 | 4.24 |
| Microcap 250 | Three down closes | above SMA200 | 4322 | 57.2% | 0.06% | 0.63% | 3.1% | -4.0% | 1.03 | 4.25 |
| Microcap 250 | Three down closes | above SMA50 | 3474 | 57.4% | 0.10% | 0.67% | 3.1% | -3.9% | 1.06 | 4.26 |

### Portfolio of 10 slots, 2024-26

| Index | Strategy | Filter | Trades | Win rate | Avg return/trade | Total return | CAGR | Max DD | Sharpe | Money invested | Rs 10 lakh became |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Nifty 500 | Bollinger | no filter | 415 | 60.2% | -0.28% | -19.4% | -7.0% | 26.0% | -0.33 | 82.6% | 8.06 lakh |
| Nifty 500 | Bollinger | 30-week bull | 293 | 62.8% | 0.08% | -5.1% | -1.8% | 15.5% | -0.08 | 56.3% | 9.49 lakh |
| Nifty 500 | Bollinger | above SMA200 | 345 | 62.9% | -0.03% | -8.7% | -3.0% | 20.3% | -0.15 | 67.1% | 9.13 lakh |
| Nifty 500 | Bollinger | above SMA50 | 312 | 59.6% | -0.41% | -18.7% | -6.7% | 24.6% | -0.47 | 64.1% | 8.13 lakh |
| Nifty 500 | Double seven | no filter | 756 | 60.8% | -0.20% | -19.7% | -7.1% | 32.7% | -0.31 | 97.0% | 8.03 lakh |
| Nifty 500 | Double seven | 30-week bull | 487 | 60.4% | -0.16% | -11.5% | -4.0% | 21.7% | -0.24 | 61.5% | 8.85 lakh |
| Nifty 500 | Double seven | above SMA200 | 606 | 61.2% | -0.21% | -16.7% | -6.0% | 26.3% | -0.34 | 76.8% | 8.33 lakh |
| Nifty 500 | Double seven | above SMA50 | 558 | 59.7% | -0.42% | -24.5% | -9.0% | 31.5% | -0.54 | 73.2% | 7.55 lakh |
| Nifty 500 | RSI(2) | no filter | 1529 | 58.7% | -0.05% | -14.8% | -5.3% | 32.7% | -0.20 | 87.8% | 8.52 lakh |
| Nifty 500 | RSI(2) | 30-week bull | 989 | 59.0% | 0.07% | 0.5% | 0.2% | 16.6% | 0.08 | 57.0% | 10.05 lakh |
| Nifty 500 | RSI(2) | above SMA200 | 1211 | 59.3% | 0.06% | -0.5% | -0.2% | 17.4% | 0.07 | 69.9% | 9.95 lakh |
| Nifty 500 | RSI(2) | above SMA50 | 1121 | 59.2% | 0.04% | -2.0% | -0.7% | 20.7% | 0.03 | 64.6% | 9.80 lakh |
| Nifty 500 | Cumulative RSI | no filter | 1341 | 58.3% | -0.13% | -22.1% | -8.0% | 44.0% | -0.37 | 90.6% | 7.79 lakh |
| Nifty 500 | Cumulative RSI | 30-week bull | 869 | 58.2% | -0.00% | -5.9% | -2.0% | 27.9% | -0.08 | 58.1% | 9.41 lakh |
| Nifty 500 | Cumulative RSI | above SMA200 | 1059 | 58.5% | -0.14% | -19.3% | -6.9% | 38.2% | -0.40 | 72.1% | 8.07 lakh |
| Nifty 500 | Cumulative RSI | above SMA50 | 987 | 58.8% | -0.08% | -13.0% | -4.6% | 32.0% | -0.24 | 67.5% | 8.70 lakh |
| Nifty 500 | Three down closes | no filter | 1689 | 57.5% | -0.14% | -26.8% | -10.0% | 45.5% | -0.45 | 91.8% | 7.32 lakh |
| Nifty 500 | Three down closes | 30-week bull | 1047 | 55.9% | -0.11% | -15.8% | -5.6% | 32.1% | -0.31 | 58.3% | 8.42 lakh |
| Nifty 500 | Three down closes | above SMA200 | 1306 | 56.8% | -0.15% | -23.0% | -8.4% | 37.9% | -0.46 | 72.3% | 7.70 lakh |
| Nifty 500 | Three down closes | above SMA50 | 1215 | 57.8% | -0.03% | -9.2% | -3.2% | 33.7% | -0.12 | 66.9% | 9.08 lakh |
| Midcap 150 | Bollinger | no filter | 349 | 59.9% | -0.04% | -5.7% | -2.0% | 20.3% | -0.06 | 67.4% | 9.43 lakh |
| Midcap 150 | Bollinger | 30-week bull | 305 | 56.4% | -0.39% | -14.7% | -5.2% | 25.0% | -0.32 | 60.3% | 8.53 lakh |
| Midcap 150 | Bollinger | above SMA200 | 316 | 57.9% | -0.28% | -12.1% | -4.2% | 22.7% | -0.25 | 62.0% | 8.79 lakh |
| Midcap 150 | Bollinger | above SMA50 | 257 | 55.3% | -0.62% | -17.9% | -6.4% | 23.3% | -0.51 | 51.3% | 8.21 lakh |
| Midcap 150 | Double seven | no filter | 690 | 60.0% | -0.08% | -11.5% | -4.0% | 18.1% | -0.14 | 90.8% | 8.85 lakh |
| Midcap 150 | Double seven | 30-week bull | 544 | 58.6% | -0.41% | -23.9% | -8.8% | 27.3% | -0.51 | 73.6% | 7.61 lakh |
| Midcap 150 | Double seven | above SMA200 | 598 | 59.9% | -0.30% | -20.9% | -7.5% | 26.4% | -0.42 | 79.9% | 7.91 lakh |
| Midcap 150 | Double seven | above SMA50 | 528 | 59.3% | -0.30% | -19.3% | -7.0% | 27.4% | -0.41 | 69.8% | 8.07 lakh |
| Midcap 150 | RSI(2) | no filter | 1175 | 58.6% | -0.10% | -16.3% | -5.8% | 26.4% | -0.30 | 69.3% | 8.37 lakh |
| Midcap 150 | RSI(2) | 30-week bull | 949 | 57.3% | -0.21% | -22.1% | -8.0% | 30.6% | -0.53 | 57.4% | 7.79 lakh |
| Midcap 150 | RSI(2) | above SMA200 | 1031 | 58.3% | -0.13% | -17.0% | -6.1% | 26.9% | -0.36 | 61.5% | 8.30 lakh |
| Midcap 150 | RSI(2) | above SMA50 | 871 | 57.7% | -0.14% | -16.0% | -5.7% | 22.8% | -0.38 | 52.7% | 8.40 lakh |
| Midcap 150 | Cumulative RSI | no filter | 1111 | 58.4% | -0.01% | -7.7% | -2.6% | 24.2% | -0.08 | 74.4% | 9.23 lakh |
| Midcap 150 | Cumulative RSI | 30-week bull | 893 | 57.3% | -0.10% | -13.6% | -4.8% | 29.5% | -0.26 | 61.5% | 8.64 lakh |
| Midcap 150 | Cumulative RSI | above SMA200 | 972 | 58.4% | -0.04% | -9.5% | -3.3% | 25.5% | -0.15 | 66.0% | 9.05 lakh |
| Midcap 150 | Cumulative RSI | above SMA50 | 835 | 58.9% | 0.03% | -3.3% | -1.1% | 20.0% | -0.01 | 56.4% | 9.67 lakh |
| Midcap 150 | Three down closes | no filter | 1341 | 57.9% | -0.08% | -15.7% | -5.6% | 31.5% | -0.27 | 74.0% | 8.43 lakh |
| Midcap 150 | Three down closes | 30-week bull | 1054 | 56.2% | -0.24% | -26.4% | -9.8% | 36.9% | -0.63 | 60.6% | 7.36 lakh |
| Midcap 150 | Three down closes | above SMA200 | 1172 | 57.4% | -0.17% | -22.4% | -8.2% | 34.5% | -0.49 | 66.3% | 7.76 lakh |
| Midcap 150 | Three down closes | above SMA50 | 991 | 57.2% | -0.13% | -16.8% | -6.0% | 27.5% | -0.39 | 55.8% | 8.32 lakh |
| Smallcap 250 | Bollinger | no filter | 334 | 56.0% | -1.11% | -37.4% | -14.6% | 39.6% | -0.73 | 70.0% | 6.26 lakh |
| Smallcap 250 | Bollinger | 30-week bull | 217 | 55.3% | -1.56% | -34.5% | -13.2% | 37.1% | -0.86 | 47.3% | 6.55 lakh |
| Smallcap 250 | Bollinger | above SMA200 | 279 | 54.1% | -1.41% | -38.3% | -15.0% | 40.6% | -0.92 | 60.3% | 6.17 lakh |
| Smallcap 250 | Bollinger | above SMA50 | 241 | 50.2% | -2.11% | -44.8% | -18.1% | 45.8% | -1.23 | 54.0% | 5.52 lakh |
| Smallcap 250 | Double seven | no filter | 729 | 61.9% | 0.07% | -5.1% | -1.8% | 36.0% | 0.03 | 92.1% | 9.49 lakh |
| Smallcap 250 | Double seven | 30-week bull | 454 | 62.3% | 0.03% | -5.8% | -2.0% | 25.3% | -0.04 | 58.3% | 9.42 lakh |
| Smallcap 250 | Double seven | above SMA200 | 588 | 61.6% | 0.08% | -3.5% | -1.2% | 24.9% | 0.03 | 75.0% | 9.65 lakh |
| Smallcap 250 | Double seven | above SMA50 | 518 | 58.9% | -0.33% | -23.5% | -8.6% | 40.7% | -0.39 | 69.2% | 7.65 lakh |
| Smallcap 250 | RSI(2) | no filter | 1287 | 58.0% | -0.08% | -17.3% | -6.2% | 35.0% | -0.21 | 77.3% | 8.27 lakh |
| Smallcap 250 | RSI(2) | 30-week bull | 833 | 58.2% | -0.09% | -12.0% | -4.2% | 27.6% | -0.19 | 49.9% | 8.80 lakh |
| Smallcap 250 | RSI(2) | above SMA200 | 1072 | 58.4% | -0.05% | -10.5% | -3.6% | 26.3% | -0.12 | 64.3% | 8.95 lakh |
| Smallcap 250 | RSI(2) | above SMA50 | 930 | 58.4% | -0.03% | -8.0% | -2.8% | 21.0% | -0.09 | 56.0% | 9.20 lakh |
| Smallcap 250 | Cumulative RSI | no filter | 1177 | 60.7% | 0.01% | -4.8% | -1.6% | 32.8% | 0.02 | 79.8% | 9.52 lakh |
| Smallcap 250 | Cumulative RSI | 30-week bull | 761 | 60.2% | -0.07% | -9.6% | -3.3% | 24.5% | -0.13 | 52.1% | 9.04 lakh |
| Smallcap 250 | Cumulative RSI | above SMA200 | 980 | 60.2% | 0.03% | -2.5% | -0.8% | 23.4% | 0.04 | 66.7% | 9.75 lakh |
| Smallcap 250 | Cumulative RSI | above SMA50 | 858 | 58.6% | 0.02% | -2.7% | -0.9% | 22.2% | 0.03 | 58.9% | 9.73 lakh |
| Smallcap 250 | Three down closes | no filter | 1522 | 58.7% | -0.04% | -12.2% | -4.3% | 41.3% | -0.10 | 83.0% | 8.78 lakh |
| Smallcap 250 | Three down closes | 30-week bull | 960 | 59.3% | 0.04% | -1.2% | -0.4% | 29.9% | 0.06 | 53.0% | 9.88 lakh |
| Smallcap 250 | Three down closes | above SMA200 | 1248 | 60.1% | 0.09% | 5.3% | 1.7% | 25.3% | 0.19 | 68.3% | 10.53 lakh |
| Smallcap 250 | Three down closes | above SMA50 | 1062 | 57.6% | -0.05% | -10.4% | -3.6% | 31.7% | -0.12 | 59.5% | 8.96 lakh |
| Microcap 250 | Bollinger | no filter | 353 | 56.1% | -0.33% | -18.4% | -6.6% | 33.8% | -0.26 | 70.1% | 8.16 lakh |
| Microcap 250 | Bollinger | 30-week bull | 232 | 56.0% | -0.60% | -14.9% | -5.3% | 26.8% | -0.28 | 46.2% | 8.51 lakh |
| Microcap 250 | Bollinger | above SMA200 | 299 | 56.9% | -0.16% | -11.9% | -4.2% | 28.4% | -0.17 | 59.9% | 8.81 lakh |
| Microcap 250 | Bollinger | above SMA50 | 252 | 55.2% | -0.58% | -15.6% | -5.5% | 28.8% | -0.29 | 49.3% | 8.44 lakh |
| Microcap 250 | Double seven | no filter | 686 | 59.6% | 0.08% | -7.4% | -2.5% | 40.7% | 0.01 | 90.8% | 9.26 lakh |
| Microcap 250 | Double seven | 30-week bull | 430 | 60.9% | 0.20% | 4.6% | 1.5% | 25.5% | 0.17 | 56.2% | 10.46 lakh |
| Microcap 250 | Double seven | above SMA200 | 551 | 59.5% | 0.23% | 2.5% | 0.8% | 31.9% | 0.14 | 73.2% | 10.25 lakh |
| Microcap 250 | Double seven | above SMA50 | 497 | 59.8% | 0.19% | 3.2% | 1.1% | 25.9% | 0.15 | 64.5% | 10.32 lakh |
| Microcap 250 | RSI(2) | no filter | 1197 | 55.8% | -0.10% | -19.3% | -6.9% | 39.6% | -0.22 | 73.6% | 8.07 lakh |
| Microcap 250 | RSI(2) | 30-week bull | 756 | 54.9% | -0.11% | -10.4% | -3.6% | 29.2% | -0.13 | 45.5% | 8.96 lakh |
| Microcap 250 | RSI(2) | above SMA200 | 983 | 54.9% | -0.12% | -18.3% | -6.6% | 36.3% | -0.26 | 60.7% | 8.17 lakh |
| Microcap 250 | RSI(2) | above SMA50 | 821 | 56.5% | 0.10% | 2.8% | 0.9% | 18.5% | 0.14 | 49.8% | 10.28 lakh |
| Microcap 250 | Cumulative RSI | no filter | 1124 | 60.0% | 0.16% | 7.8% | 2.5% | 28.0% | 0.23 | 77.5% | 10.78 lakh |
| Microcap 250 | Cumulative RSI | 30-week bull | 696 | 59.2% | 0.07% | 2.8% | 0.9% | 26.4% | 0.14 | 48.5% | 10.28 lakh |
| Microcap 250 | Cumulative RSI | above SMA200 | 922 | 60.0% | 0.17% | 8.0% | 2.6% | 25.7% | 0.23 | 64.0% | 10.80 lakh |
| Microcap 250 | Cumulative RSI | above SMA50 | 769 | 61.1% | 0.33% | 21.8% | 6.8% | 16.0% | 0.48 | 53.0% | 12.18 lakh |
| Microcap 250 | Three down closes | no filter | 1386 | 57.6% | -0.09% | -20.9% | -7.6% | 44.1% | -0.25 | 79.8% | 7.91 lakh |
| Microcap 250 | Three down closes | 30-week bull | 886 | 57.7% | -0.07% | -8.3% | -2.9% | 29.2% | -0.09 | 50.2% | 9.17 lakh |
| Microcap 250 | Three down closes | above SMA200 | 1140 | 57.7% | -0.01% | -10.5% | -3.7% | 33.6% | -0.09 | 65.7% | 8.95 lakh |
| Microcap 250 | Three down closes | above SMA50 | 945 | 57.0% | 0.04% | -3.2% | -1.1% | 20.7% | 0.02 | 54.5% | 9.68 lakh |

## How often each state was on

| Index | Definition | Bull | Neutral | Bear | Switches |
|---|---|---|---|---|---|
| Nifty 500 | 30-week trend | 59% | 21% | 21% | 20 |
| Nifty 500 | above SMA200 | 72% | 0% | 28% | 12 |
| Nifty 500 | above SMA50 | 65% | 0% | 35% | 22 |
| Midcap 150 | 30-week trend | 70% | 17% | 13% | 21 |
| Midcap 150 | above SMA200 | 80% | 0% | 20% | 8 |
| Midcap 150 | above SMA50 | 65% | 0% | 35% | 20 |
| Smallcap 250 | 30-week trend | 56% | 24% | 19% | 14 |
| Smallcap 250 | above SMA200 | 74% | 0% | 26% | 8 |
| Smallcap 250 | above SMA50 | 62% | 0% | 38% | 20 |
| Microcap 250 | 30-week trend | 54% | 26% | 19% | 11 |
| Microcap 250 | above SMA200 | 72% | 0% | 28% | 10 |
| Microcap 250 | above SMA50 | 58% | 0% | 42% | 19 |

## Run

```bash
.env/bin/python -m strategies.research.momentum.market_regime.momentum
.env/bin/python -m strategies.research.momentum.market_regime.swing
.env/bin/python -m strategies.research.momentum.market_regime.report
```
