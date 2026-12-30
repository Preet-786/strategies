# Improving the reversion setups

"Filtered" means signal-day volume above 1.5x its 20-day average, and Nifty 500 above its 200-day average.
Both are read at the close before the buy. Cost is 0.2% per side. Demerger-affected trades are left out.

**Signals** are every trade the rule produced. **Portfolio** is what 10 equal slots could actually buy, most liquid first. Idle money earns nothing unless stated.

## Verdict

- The filter raises the average return per signal in 2024-25, mostly in 2024. It does not hold in 2026, and changes little in 2022-23.
- At portfolio level no setup on the combined 750 made money over 2024-26.
- Midcap 150 is the one index where all five filtered setups made money, about 2% to 5% a year. NIFTY 500 returned more.
- A 10% stop and a 10-session limit made results worse. No buy order or slot count that did well in 2024-25 made money in 2026.

## Each index, 2024-26: signals

| Index | Strategy | Filter | Signals | Win rate | Avg return/trade | Median | Avg win | Avg loss | Profit factor | Sessions held |
|---|---|---|---|---|---|---|---|---|---|---|
| Nifty 500 | Bollinger | None | 2652 | 65.0% | 0.74% | 2.25% | 4.9% | -6.9% | 1.31 | 13.45 |
| Nifty 500 | Bollinger | Filtered | 886 | 69.1% | 2.19% | 2.92% | 5.7% | -5.7% | 2.23 | 12.91 |
| Nifty 500 | Double seven | None | 10504 | 63.3% | 0.38% | 1.37% | 3.7% | -5.4% | 1.19 | 9.18 |
| Nifty 500 | Double seven | Filtered | 2319 | 65.1% | 1.08% | 1.58% | 4.3% | -5.0% | 1.62 | 9.30 |
| Nifty 500 | RSI(2) | None | 9093 | 59.0% | 0.08% | 0.67% | 2.6% | -3.6% | 1.05 | 4.28 |
| Nifty 500 | RSI(2) | Filtered | 1614 | 60.8% | 0.43% | 0.82% | 2.9% | -3.3% | 1.33 | 4.26 |
| Nifty 500 | Cumulative RSI | None | 9216 | 60.4% | 0.10% | 0.77% | 2.6% | -3.8% | 1.07 | 4.93 |
| Nifty 500 | Cumulative RSI | Filtered | 1539 | 63.5% | 0.46% | 0.94% | 2.9% | -3.7% | 1.34 | 5.00 |
| Nifty 500 | Three down closes | None | 10325 | 58.2% | -0.00% | 0.55% | 2.5% | -3.4% | 1.00 | 4.11 |
| Nifty 500 | Three down closes | Filtered | 1300 | 60.5% | 0.30% | 0.76% | 2.7% | -3.3% | 1.23 | 4.14 |
| Midcap 150 | Bollinger | None | 810 | 65.2% | 0.70% | 2.11% | 4.6% | -6.7% | 1.30 | 13.36 |
| Midcap 150 | Bollinger | Filtered | 278 | 66.2% | 1.93% | 2.75% | 5.6% | -5.2% | 2.10 | 13.16 |
| Midcap 150 | Double seven | None | 3163 | 62.9% | 0.32% | 1.35% | 3.6% | -5.2% | 1.16 | 9.23 |
| Midcap 150 | Double seven | Filtered | 771 | 64.2% | 0.92% | 1.59% | 4.2% | -4.9% | 1.52 | 9.33 |
| Midcap 150 | RSI(2) | None | 2712 | 59.3% | 0.06% | 0.70% | 2.5% | -3.5% | 1.04 | 4.26 |
| Midcap 150 | RSI(2) | Filtered | 532 | 60.7% | 0.47% | 0.92% | 2.8% | -3.2% | 1.38 | 4.28 |
| Midcap 150 | Cumulative RSI | None | 2791 | 60.4% | 0.10% | 0.75% | 2.5% | -3.6% | 1.07 | 4.88 |
| Midcap 150 | Cumulative RSI | Filtered | 521 | 62.8% | 0.55% | 1.02% | 2.9% | -3.4% | 1.43 | 4.88 |
| Midcap 150 | Three down closes | None | 3046 | 58.4% | -0.04% | 0.57% | 2.3% | -3.3% | 0.97 | 4.11 |
| Midcap 150 | Three down closes | Filtered | 427 | 59.0% | 0.27% | 0.83% | 2.6% | -3.1% | 1.21 | 4.11 |
| Smallcap 250 | Bollinger | None | 1246 | 64.0% | 0.86% | 2.61% | 5.5% | -7.5% | 1.32 | 13.64 |
| Smallcap 250 | Bollinger | Filtered | 360 | 71.1% | 3.05% | 3.79% | 6.9% | -6.4% | 2.64 | 12.54 |
| Smallcap 250 | Double seven | None | 5025 | 62.8% | 0.37% | 1.47% | 4.2% | -6.1% | 1.17 | 9.32 |
| Smallcap 250 | Double seven | Filtered | 901 | 64.6% | 1.28% | 2.06% | 5.2% | -5.9% | 1.61 | 9.45 |
| Smallcap 250 | RSI(2) | None | 4413 | 58.4% | 0.08% | 0.76% | 3.0% | -4.0% | 1.05 | 4.36 |
| Smallcap 250 | RSI(2) | Filtered | 624 | 62.5% | 0.56% | 1.17% | 3.5% | -4.3% | 1.34 | 4.35 |
| Smallcap 250 | Cumulative RSI | None | 4447 | 59.8% | 0.11% | 0.86% | 3.0% | -4.2% | 1.06 | 5.04 |
| Smallcap 250 | Cumulative RSI | Filtered | 593 | 63.2% | 0.45% | 1.06% | 3.5% | -4.7% | 1.26 | 5.30 |
| Smallcap 250 | Three down closes | None | 5126 | 58.2% | 0.04% | 0.66% | 2.8% | -3.8% | 1.02 | 4.17 |
| Smallcap 250 | Three down closes | Filtered | 507 | 62.5% | 0.41% | 1.00% | 3.2% | -4.3% | 1.26 | 4.33 |
| Microcap 250 | Bollinger | None | 1212 | 65.3% | 1.23% | 2.80% | 6.1% | -7.9% | 1.45 | 13.59 |
| Microcap 250 | Bollinger | Filtered | 337 | 64.1% | 1.77% | 2.89% | 7.1% | -7.7% | 1.64 | 14.41 |
| Microcap 250 | Double seven | None | 4706 | 60.5% | 0.51% | 1.46% | 4.8% | -6.1% | 1.21 | 9.48 |
| Microcap 250 | Double seven | Filtered | 844 | 58.5% | 1.04% | 1.27% | 6.1% | -6.1% | 1.41 | 10.24 |
| Microcap 250 | RSI(2) | None | 4125 | 57.5% | 0.24% | 0.66% | 3.3% | -3.9% | 1.14 | 4.36 |
| Microcap 250 | RSI(2) | Filtered | 595 | 59.0% | 0.81% | 1.06% | 4.3% | -4.2% | 1.47 | 4.53 |
| Microcap 250 | Cumulative RSI | None | 4224 | 60.5% | 0.35% | 1.00% | 3.4% | -4.3% | 1.20 | 5.08 |
| Microcap 250 | Cumulative RSI | Filtered | 559 | 60.5% | 0.95% | 1.13% | 4.4% | -4.4% | 1.55 | 5.37 |
| Microcap 250 | Three down closes | None | 4789 | 57.4% | 0.03% | 0.65% | 3.1% | -4.0% | 1.02 | 4.25 |
| Microcap 250 | Three down closes | Filtered | 487 | 61.0% | 0.91% | 1.00% | 4.2% | -4.2% | 1.56 | 4.26 |
| Combined 750 | Bollinger | None | 3856 | 65.2% | 0.90% | 2.39% | 5.2% | -7.2% | 1.36 | 13.49 |
| Combined 750 | Bollinger | Filtered | 1222 | 67.7% | 2.07% | 2.90% | 6.1% | -6.3% | 2.01 | 13.33 |
| Combined 750 | Double seven | None | 15181 | 62.5% | 0.42% | 1.39% | 4.1% | -5.6% | 1.20 | 9.27 |
| Combined 750 | Double seven | Filtered | 3161 | 63.4% | 1.07% | 1.55% | 4.8% | -5.3% | 1.55 | 9.56 |
| Combined 750 | RSI(2) | None | 13206 | 58.5% | 0.12% | 0.67% | 2.8% | -3.7% | 1.08 | 4.30 |
| Combined 750 | RSI(2) | Filtered | 2209 | 60.3% | 0.53% | 0.84% | 3.2% | -3.6% | 1.37 | 4.33 |
| Combined 750 | Cumulative RSI | None | 13423 | 60.4% | 0.18% | 0.82% | 2.9% | -3.9% | 1.11 | 4.97 |
| Combined 750 | Cumulative RSI | Filtered | 2098 | 62.7% | 0.59% | 0.97% | 3.3% | -3.9% | 1.41 | 5.10 |
| Combined 750 | Three down closes | None | 15103 | 57.9% | 0.01% | 0.58% | 2.6% | -3.6% | 1.00 | 4.15 |
| Combined 750 | Three down closes | Filtered | 1787 | 60.6% | 0.47% | 0.81% | 3.1% | -3.6% | 1.33 | 4.17 |

## Each index, 2024-26: portfolio

| Index | Strategy | Filter | Trades | Win rate | Avg return/trade | Total return | CAGR | Max DD | Sharpe | Money invested | Rs 10 lakh became | CAGR if idle cash earns 6% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nifty 500 | Bollinger | None | 415 | 60.2% | -0.28% | -19.4% | -7.0% | 26.0% | -0.33 | 82.6% | 8.06 lakh | -6.0% |
| Nifty 500 | Bollinger | Filtered | 279 | 60.2% | 0.19% | 0.5% | 0.2% | 11.8% | 0.07 | 55.4% | 10.05 lakh | 2.8% |
| Nifty 500 | Double seven | None | 756 | 60.8% | -0.20% | -19.7% | -7.1% | 32.7% | -0.31 | 97.0% | 8.03 lakh | -6.9% |
| Nifty 500 | Double seven | Filtered | 531 | 58.6% | 0.18% | 2.1% | 0.7% | 23.5% | 0.12 | 71.3% | 10.21 lakh | 2.4% |
| Nifty 500 | RSI(2) | None | 1529 | 58.7% | -0.05% | -14.8% | -5.3% | 32.7% | -0.20 | 87.8% | 8.52 lakh | -4.6% |
| Nifty 500 | RSI(2) | Filtered | 828 | 57.4% | 0.06% | -0.2% | -0.1% | 14.9% | 0.05 | 50.1% | 9.98 lakh | 2.9% |
| Nifty 500 | Cumulative RSI | None | 1341 | 58.3% | -0.13% | -22.1% | -8.0% | 44.0% | -0.37 | 90.6% | 7.79 lakh | -7.5% |
| Nifty 500 | Cumulative RSI | Filtered | 736 | 60.5% | 0.12% | 5.3% | 1.8% | 11.3% | 0.21 | 51.6% | 10.53 lakh | 4.7% |
| Nifty 500 | Three down closes | None | 1689 | 57.5% | -0.14% | -26.8% | -10.0% | 45.5% | -0.45 | 91.8% | 7.32 lakh | -9.5% |
| Nifty 500 | Three down closes | Filtered | 770 | 58.3% | -0.12% | -14.3% | -5.0% | 19.9% | -0.42 | 45.4% | 8.57 lakh | -1.9% |
| Midcap 150 | Bollinger | None | 349 | 59.9% | -0.04% | -5.7% | -2.0% | 20.3% | -0.06 | 67.4% | 9.43 lakh | -0.0% |
| Midcap 150 | Bollinger | Filtered | 188 | 59.0% | 0.77% | 14.0% | 4.5% | 8.8% | 0.53 | 36.6% | 11.40 lakh | 8.5% |
| Midcap 150 | Double seven | None | 690 | 60.0% | -0.08% | -11.5% | -4.0% | 18.1% | -0.14 | 90.8% | 8.85 lakh | -3.5% |
| Midcap 150 | Double seven | Filtered | 413 | 59.8% | 0.30% | 8.7% | 2.8% | 9.5% | 0.30 | 56.0% | 10.87 lakh | 5.6% |
| Midcap 150 | RSI(2) | None | 1175 | 58.6% | -0.10% | -16.3% | -5.8% | 26.4% | -0.30 | 69.3% | 8.37 lakh | -4.1% |
| Midcap 150 | RSI(2) | Filtered | 461 | 59.2% | 0.25% | 10.3% | 3.4% | 10.3% | 0.43 | 27.1% | 11.03 lakh | 7.9% |
| Midcap 150 | Cumulative RSI | None | 1111 | 58.4% | -0.01% | -7.7% | -2.6% | 24.2% | -0.08 | 74.4% | 9.23 lakh | -1.1% |
| Midcap 150 | Cumulative RSI | Filtered | 442 | 61.3% | 0.37% | 16.4% | 5.2% | 7.1% | 0.61 | 29.4% | 11.64 lakh | 9.7% |
| Midcap 150 | Three down closes | None | 1341 | 57.9% | -0.08% | -15.7% | -5.6% | 31.5% | -0.27 | 74.0% | 8.43 lakh | -4.1% |
| Midcap 150 | Three down closes | Filtered | 392 | 59.4% | 0.19% | 6.1% | 2.0% | 13.5% | 0.30 | 21.9% | 10.61 lakh | 6.8% |
| Smallcap 250 | Bollinger | None | 334 | 56.0% | -1.11% | -37.4% | -14.6% | 39.6% | -0.73 | 70.0% | 6.26 lakh | -13.0% |
| Smallcap 250 | Bollinger | Filtered | 207 | 64.3% | 0.79% | 13.9% | 4.5% | 14.1% | 0.44 | 39.6% | 11.39 lakh | 8.3% |
| Smallcap 250 | Double seven | None | 729 | 61.9% | 0.07% | -5.1% | -1.8% | 36.0% | 0.03 | 92.1% | 9.49 lakh | -1.3% |
| Smallcap 250 | Double seven | Filtered | 428 | 58.2% | -0.05% | -11.0% | -3.8% | 24.5% | -0.21 | 60.1% | 8.90 lakh | -1.5% |
| Smallcap 250 | RSI(2) | None | 1287 | 58.0% | -0.08% | -17.3% | -6.2% | 35.0% | -0.21 | 77.3% | 8.27 lakh | -4.9% |
| Smallcap 250 | RSI(2) | Filtered | 477 | 59.3% | 0.06% | 1.1% | 0.4% | 14.8% | 0.09 | 28.9% | 10.11 lakh | 4.7% |
| Smallcap 250 | Cumulative RSI | None | 1177 | 60.7% | 0.01% | -4.8% | -1.6% | 32.8% | 0.02 | 79.8% | 9.52 lakh | -0.5% |
| Smallcap 250 | Cumulative RSI | Filtered | 428 | 60.3% | -0.06% | -4.2% | -1.4% | 18.9% | -0.08 | 32.0% | 9.58 lakh | 2.6% |
| Smallcap 250 | Three down closes | None | 1522 | 58.7% | -0.04% | -12.2% | -4.3% | 41.3% | -0.10 | 83.0% | 8.78 lakh | -3.3% |
| Smallcap 250 | Three down closes | Filtered | 417 | 60.9% | -0.05% | -3.6% | -1.2% | 16.2% | -0.07 | 25.2% | 9.64 lakh | 3.3% |
| Microcap 250 | Bollinger | None | 353 | 56.1% | -0.33% | -18.4% | -6.6% | 33.8% | -0.26 | 70.1% | 8.16 lakh | -4.9% |
| Microcap 250 | Bollinger | Filtered | 208 | 59.1% | 0.17% | 0.6% | 0.2% | 19.3% | 0.09 | 42.0% | 10.06 lakh | 3.7% |
| Microcap 250 | Double seven | None | 686 | 59.6% | 0.08% | -7.4% | -2.5% | 40.7% | 0.01 | 90.8% | 9.26 lakh | -2.0% |
| Microcap 250 | Double seven | Filtered | 382 | 51.8% | -0.21% | -14.9% | -5.3% | 26.4% | -0.28 | 57.3% | 8.51 lakh | -2.8% |
| Microcap 250 | RSI(2) | None | 1197 | 55.8% | -0.10% | -19.3% | -6.9% | 39.6% | -0.22 | 73.6% | 8.07 lakh | -5.5% |
| Microcap 250 | RSI(2) | Filtered | 446 | 54.3% | 0.08% | -0.4% | -0.1% | 21.8% | 0.05 | 29.3% | 9.96 lakh | 4.2% |
| Microcap 250 | Cumulative RSI | None | 1124 | 60.0% | 0.16% | 7.8% | 2.5% | 28.0% | 0.23 | 77.5% | 10.78 lakh | 3.9% |
| Microcap 250 | Cumulative RSI | Filtered | 420 | 57.9% | 0.47% | 18.1% | 5.8% | 13.0% | 0.51 | 31.0% | 11.81 lakh | 10.2% |
| Microcap 250 | Three down closes | None | 1386 | 57.6% | -0.09% | -20.9% | -7.6% | 44.1% | -0.25 | 79.8% | 7.91 lakh | -6.5% |
| Microcap 250 | Three down closes | Filtered | 408 | 58.3% | 0.35% | 11.1% | 3.6% | 16.3% | 0.38 | 24.4% | 11.11 lakh | 8.3% |
| Combined 750 | Bollinger | None | 437 | 60.2% | 0.20% | -2.5% | -0.8% | 23.0% | 0.05 | 85.9% | 9.75 lakh | -0.0% |
| Combined 750 | Bollinger | Filtered | 304 | 58.2% | 0.18% | -0.6% | -0.2% | 14.8% | 0.05 | 61.4% | 9.94 lakh | 2.1% |
| Combined 750 | Double seven | None | 747 | 58.0% | -0.36% | -28.0% | -10.4% | 42.6% | -0.47 | 97.9% | 7.20 lakh | -10.3% |
| Combined 750 | Double seven | Filtered | 531 | 57.6% | 0.04% | -5.0% | -1.7% | 28.5% | -0.05 | 74.3% | 9.50 lakh | -0.2% |
| Combined 750 | RSI(2) | None | 1558 | 58.4% | -0.11% | -23.1% | -8.5% | 38.2% | -0.37 | 91.1% | 7.69 lakh | -8.0% |
| Combined 750 | RSI(2) | Filtered | 905 | 55.0% | -0.14% | -16.0% | -5.7% | 26.0% | -0.39 | 57.1% | 8.40 lakh | -3.2% |
| Combined 750 | Cumulative RSI | None | 1401 | 59.0% | -0.03% | -11.4% | -4.0% | 37.3% | -0.11 | 93.0% | 8.86 lakh | -3.6% |
| Combined 750 | Cumulative RSI | Filtered | 801 | 58.2% | 0.01% | -3.9% | -1.3% | 19.6% | -0.04 | 58.2% | 9.61 lakh | 1.2% |
| Combined 750 | Three down closes | None | 1736 | 57.9% | -0.10% | -22.6% | -8.2% | 46.1% | -0.32 | 94.4% | 7.74 lakh | -7.9% |
| Combined 750 | Three down closes | Filtered | 886 | 57.9% | -0.08% | -14.5% | -5.1% | 28.3% | -0.37 | 53.0% | 8.55 lakh | -2.5% |

The 6% rate is an assumption, not market data.

## Each index by year: total portfolio return

| Index | Strategy | Filter | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| Combined 750 | Bollinger | None | 4.0% | 8.1% | -14.8% |
| Combined 750 | Bollinger | Filtered | 3.8% | 2.2% | -7.0% |
| Combined 750 | Cumulative RSI | None | 27.3% | -14.0% | -18.0% |
| Combined 750 | Cumulative RSI | Filtered | 5.2% | 8.7% | -15.2% |
| Combined 750 | Double seven | None | -4.2% | -26.1% | -5.4% |
| Combined 750 | Double seven | Filtered | 9.3% | -6.5% | -10.4% |
| Combined 750 | Three down closes | None | 4.2% | -21.0% | -5.9% |
| Combined 750 | Three down closes | Filtered | -2.5% | -0.4% | -12.9% |
| Combined 750 | RSI(2) | None | 13.9% | -18.0% | -16.3% |
| Combined 750 | RSI(2) | Filtered | -1.7% | -5.2% | -10.9% |
| Nifty 500 | Bollinger | None | -5.1% | 5.5% | -20.3% |
| Nifty 500 | Bollinger | Filtered | 2.0% | 3.4% | -4.8% |
| Nifty 500 | Cumulative RSI | None | 20.9% | -21.6% | -17.4% |
| Nifty 500 | Cumulative RSI | Filtered | 5.6% | 7.0% | -7.6% |
| Nifty 500 | Double seven | None | 1.9% | -17.7% | -10.8% |
| Nifty 500 | Double seven | Filtered | 7.0% | 1.6% | -7.0% |
| Nifty 500 | Three down closes | None | -0.7% | -18.0% | -8.2% |
| Nifty 500 | Three down closes | Filtered | -8.0% | -0.4% | -7.6% |
| Nifty 500 | RSI(2) | None | 11.1% | -13.5% | -12.5% |
| Nifty 500 | RSI(2) | Filtered | 4.0% | 1.0% | -5.9% |
| Microcap 250 | Bollinger | None | 1.5% | -19.8% | 6.6% |
| Microcap 250 | Bollinger | Filtered | 16.3% | -2.9% | -1.7% |
| Microcap 250 | Cumulative RSI | None | 13.2% | -1.8% | -3.8% |
| Microcap 250 | Cumulative RSI | Filtered | 15.9% | 0.6% | 2.7% |
| Microcap 250 | Double seven | None | 14.5% | -21.0% | -5.3% |
| Microcap 250 | Double seven | Filtered | 5.9% | -7.6% | -6.7% |
| Microcap 250 | Three down closes | None | 13.6% | -25.9% | -5.2% |
| Microcap 250 | Three down closes | Filtered | 9.4% | 0.9% | 0.3% |
| Microcap 250 | RSI(2) | None | 10.5% | -24.6% | -2.8% |
| Microcap 250 | RSI(2) | Filtered | 10.7% | -7.3% | -2.9% |
| Midcap 150 | Bollinger | None | -1.6% | -11.2% | 3.0% |
| Midcap 150 | Bollinger | Filtered | 14.6% | -0.8% | -0.9% |
| Midcap 150 | Cumulative RSI | None | 9.2% | -6.3% | -9.7% |
| Midcap 150 | Cumulative RSI | Filtered | 12.3% | 5.9% | -3.0% |
| Midcap 150 | Double seven | None | -3.7% | -1.7% | -4.8% |
| Midcap 150 | Double seven | Filtered | 8.6% | -1.7% | 2.2% |
| Midcap 150 | Three down closes | None | 1.0% | -8.5% | -7.5% |
| Midcap 150 | Three down closes | Filtered | 0.2% | 5.0% | -0.3% |
| Midcap 150 | RSI(2) | None | -1.6% | -7.7% | -8.8% |
| Midcap 150 | RSI(2) | Filtered | 3.3% | 3.5% | 2.2% |
| Smallcap 250 | Bollinger | None | -18.0% | -9.3% | -11.7% |
| Smallcap 250 | Bollinger | Filtered | 23.9% | -5.8% | 0.1% |
| Smallcap 250 | Cumulative RSI | None | -3.0% | -11.8% | 9.3% |
| Smallcap 250 | Cumulative RSI | Filtered | 7.2% | -3.3% | -6.8% |
| Smallcap 250 | Double seven | None | -0.5% | -16.4% | 10.0% |
| Smallcap 250 | Double seven | Filtered | -8.0% | 9.2% | -10.1% |
| Smallcap 250 | Three down closes | None | 16.0% | -25.4% | -1.8% |
| Smallcap 250 | Three down closes | Filtered | 1.6% | -2.4% | -2.9% |
| Smallcap 250 | RSI(2) | None | 9.7% | -17.9% | -9.7% |
| Smallcap 250 | RSI(2) | Filtered | 7.8% | 0.8% | -7.0% |

## Combined 750 by period: signals

2022-23 (from July 2022) was not used to choose anything. Index history starts in 2024, so that period uses the 750 most traded stocks at the time.

| Strategy | Filter | Period | Signals | Win rate | Avg return/trade | Median | Avg win | Avg loss | Profit factor | Sessions held |
|---|---|---|---|---|---|---|---|---|---|---|
| Bollinger | None | 2022-23 | 2101 | 71.5% | 1.93% | 2.58% | 5.1% | -6.1% | 2.12 | 13.17 |
| Bollinger | None | 2024 | 1888 | 69.8% | 1.93% | 3.27% | 5.8% | -7.1% | 1.90 | 12.76 |
| Bollinger | None | 2025 | 1019 | 59.3% | -0.70% | 1.39% | 4.4% | -8.1% | 0.79 | 14.55 |
| Bollinger | None | 2026 | 954 | 62.3% | 0.58% | 1.90% | 4.8% | -6.4% | 1.24 | 13.81 |
| Bollinger | None | 2024-26 | 3861 | 65.2% | 0.90% | 2.39% | 5.2% | -7.2% | 1.36 | 13.49 |
| Bollinger | Filtered | 2022-23 | 709 | 69.7% | 1.85% | 2.53% | 5.2% | -5.8% | 2.04 | 13.62 |
| Bollinger | Filtered | 2024 | 792 | 73.1% | 3.25% | 3.91% | 6.9% | -6.6% | 2.82 | 12.43 |
| Bollinger | Filtered | 2025 | 284 | 58.8% | -0.06% | 1.51% | 3.9% | -5.8% | 0.98 | 14.81 |
| Bollinger | Filtered | 2026 | 145 | 55.9% | -0.16% | 0.82% | 4.9% | -6.6% | 0.95 | 15.32 |
| Bollinger | Filtered | 2024-26 | 1221 | 67.7% | 2.07% | 2.91% | 6.1% | -6.4% | 2.01 | 13.33 |
| Double seven | None | 2022-23 | 9304 | 67.1% | 1.18% | 1.68% | 4.0% | -4.6% | 1.78 | 8.66 |
| Double seven | None | 2024 | 7306 | 63.6% | 0.83% | 1.61% | 4.4% | -5.4% | 1.42 | 8.87 |
| Double seven | None | 2025 | 4076 | 61.3% | -0.17% | 1.11% | 3.5% | -6.0% | 0.93 | 9.79 |
| Double seven | None | 2026 | 3816 | 61.5% | 0.29% | 1.37% | 4.0% | -5.6% | 1.13 | 9.50 |
| Double seven | None | 2024-26 | 15198 | 62.5% | 0.42% | 1.39% | 4.1% | -5.6% | 1.20 | 9.27 |
| Double seven | Filtered | 2022-23 | 1956 | 63.1% | 1.24% | 1.48% | 4.3% | -3.9% | 1.85 | 9.07 |
| Double seven | Filtered | 2024 | 1938 | 66.5% | 1.75% | 2.04% | 5.3% | -5.4% | 1.97 | 9.11 |
| Double seven | Filtered | 2025 | 774 | 58.5% | 0.01% | 1.02% | 3.7% | -5.1% | 1.01 | 10.16 |
| Double seven | Filtered | 2026 | 451 | 58.3% | -0.02% | 0.93% | 3.9% | -5.6% | 0.99 | 10.41 |
| Double seven | Filtered | 2024-26 | 3163 | 63.4% | 1.07% | 1.56% | 4.8% | -5.3% | 1.55 | 9.55 |
| RSI(2) | None | 2022-23 | 7696 | 63.9% | 0.73% | 0.93% | 2.9% | -3.2% | 1.64 | 4.01 |
| RSI(2) | None | 2024 | 6406 | 59.1% | 0.34% | 0.74% | 3.1% | -3.6% | 1.23 | 4.24 |
| RSI(2) | None | 2025 | 3550 | 57.5% | -0.19% | 0.53% | 2.5% | -3.8% | 0.88 | 4.43 |
| RSI(2) | None | 2026 | 3254 | 58.5% | 0.05% | 0.72% | 2.7% | -3.7% | 1.03 | 4.29 |
| RSI(2) | None | 2024-26 | 13210 | 58.5% | 0.13% | 0.67% | 2.8% | -3.7% | 1.08 | 4.30 |
| RSI(2) | Filtered | 2022-23 | 1356 | 62.2% | 0.70% | 0.88% | 3.1% | -3.3% | 1.56 | 4.17 |
| RSI(2) | Filtered | 2024 | 1338 | 61.7% | 0.91% | 1.00% | 3.6% | -3.4% | 1.69 | 4.21 |
| RSI(2) | Filtered | 2025 | 570 | 59.8% | -0.04% | 0.65% | 2.3% | -3.6% | 0.97 | 4.39 |
| RSI(2) | Filtered | 2026 | 300 | 55.3% | -0.07% | 0.61% | 3.2% | -4.1% | 0.96 | 4.76 |
| RSI(2) | Filtered | 2024-26 | 2208 | 60.3% | 0.53% | 0.84% | 3.2% | -3.6% | 1.38 | 4.33 |
| Cumulative RSI | None | 2022-23 | 7800 | 66.4% | 0.83% | 1.13% | 3.0% | -3.4% | 1.73 | 4.72 |
| Cumulative RSI | None | 2024 | 6477 | 60.9% | 0.42% | 0.90% | 3.1% | -3.8% | 1.28 | 4.94 |
| Cumulative RSI | None | 2025 | 3647 | 61.0% | -0.10% | 0.72% | 2.5% | -4.1% | 0.94 | 5.03 |
| Cumulative RSI | None | 2026 | 3308 | 59.0% | 0.01% | 0.77% | 2.8% | -4.0% | 1.01 | 4.97 |
| Cumulative RSI | None | 2024-26 | 13432 | 60.5% | 0.18% | 0.82% | 2.9% | -3.9% | 1.11 | 4.97 |
| Cumulative RSI | Filtered | 2022-23 | 1210 | 65.7% | 0.85% | 1.09% | 3.2% | -3.6% | 1.69 | 4.92 |
| Cumulative RSI | Filtered | 2024 | 1294 | 63.7% | 0.92% | 1.10% | 3.6% | -3.7% | 1.68 | 5.04 |
| Cumulative RSI | Filtered | 2025 | 530 | 64.2% | 0.23% | 0.88% | 2.5% | -3.8% | 1.17 | 4.92 |
| Cumulative RSI | Filtered | 2026 | 273 | 55.3% | -0.30% | 0.58% | 3.3% | -4.8% | 0.86 | 5.71 |
| Cumulative RSI | Filtered | 2024-26 | 2097 | 62.7% | 0.59% | 0.97% | 3.3% | -3.9% | 1.41 | 5.10 |
| Three down closes | None | 2022-23 | 9214 | 63.8% | 0.61% | 0.81% | 2.7% | -3.1% | 1.54 | 3.82 |
| Three down closes | None | 2024 | 7327 | 58.8% | 0.20% | 0.68% | 2.9% | -3.6% | 1.13 | 4.10 |
| Three down closes | None | 2025 | 4030 | 55.8% | -0.33% | 0.37% | 2.3% | -3.6% | 0.79 | 4.29 |
| Three down closes | None | 2026 | 3764 | 58.8% | 0.01% | 0.65% | 2.6% | -3.6% | 1.01 | 4.11 |
| Three down closes | None | 2024-26 | 15121 | 58.0% | 0.01% | 0.58% | 2.6% | -3.6% | 1.01 | 4.15 |
| Three down closes | Filtered | 2022-23 | 1017 | 66.8% | 0.99% | 1.06% | 3.0% | -3.1% | 1.95 | 3.85 |
| Three down closes | Filtered | 2024 | 1115 | 61.0% | 0.69% | 0.84% | 3.4% | -3.5% | 1.51 | 4.14 |
| Three down closes | Filtered | 2025 | 434 | 60.8% | 0.12% | 0.66% | 2.4% | -3.4% | 1.09 | 4.05 |
| Three down closes | Filtered | 2026 | 237 | 58.2% | 0.04% | 0.77% | 3.1% | -4.2% | 1.02 | 4.54 |
| Three down closes | Filtered | 2024-26 | 1786 | 60.6% | 0.46% | 0.81% | 3.1% | -3.6% | 1.33 | 4.17 |

## Combined 750 by period: portfolio

| Strategy | Filter | Period | Trades | Win rate | Avg return/trade | Total return | CAGR | Max DD | Sharpe | Money invested | Rs 10 lakh became |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Bollinger | None | 2022-23 | 261 | 67.0% | 0.27% | 4.9% | 3.3% | 23.1% | 0.30 | 92.0% | 10.49 lakh |
| Bollinger | None | 2024 | 162 | 58.6% | 0.07% | 3.5% | 3.5% | 12.9% | 0.28 | 86.3% | 10.35 lakh |
| Bollinger | None | 2025 | 152 | 65.1% | 0.64% | 8.1% | 8.2% | 16.9% | 0.54 | 82.2% | 10.81 lakh |
| Bollinger | None | 2026 | 132 | 53.8% | -0.56% | -14.8% | -15.1% | 18.2% | -0.83 | 88.7% | 8.52 lakh |
| Bollinger | None | 2024-26 | 439 | 59.7% | 0.19% | -3.0% | -1.0% | 23.0% | 0.04 | 86.1% | 9.70 lakh |
| Bollinger | Filtered | 2022-23 | 207 | 70.0% | 1.04% | 21.5% | 13.9% | 13.0% | 1.10 | 76.7% | 12.15 lakh |
| Bollinger | Filtered | 2024 | 138 | 62.3% | 0.12% | 1.3% | 1.3% | 10.6% | 0.16 | 79.2% | 10.13 lakh |
| Bollinger | Filtered | 2025 | 99 | 55.6% | 0.11% | 2.2% | 2.2% | 6.3% | 0.27 | 53.3% | 10.22 lakh |
| Bollinger | Filtered | 2026 | 67 | 55.2% | -0.29% | -7.0% | -7.2% | 10.5% | -0.60 | 46.3% | 9.30 lakh |
| Bollinger | Filtered | 2024-26 | 301 | 58.8% | 0.10% | -3.0% | -1.0% | 14.8% | -0.01 | 61.5% | 9.70 lakh |
| Double seven | None | 2022-23 | 460 | 64.1% | 0.51% | 22.2% | 14.3% | 18.1% | 0.93 | 99.5% | 12.22 lakh |
| Double seven | None | 2024 | 269 | 57.2% | -0.12% | -3.9% | -3.9% | 15.8% | -0.08 | 98.0% | 9.61 lakh |
| Double seven | None | 2025 | 240 | 53.8% | -1.15% | -26.1% | -26.2% | 29.2% | -1.46 | 95.9% | 7.39 lakh |
| Double seven | None | 2026 | 240 | 59.6% | -0.10% | -5.4% | -5.5% | 21.2% | -0.21 | 99.3% | 9.46 lakh |
| Double seven | None | 2024-26 | 746 | 57.5% | -0.35% | -27.8% | -10.3% | 42.6% | -0.47 | 97.9% | 7.22 lakh |
| Double seven | Filtered | 2022-23 | 342 | 67.3% | 0.65% | 19.6% | 12.7% | 16.1% | 0.97 | 83.9% | 11.96 lakh |
| Double seven | Filtered | 2024 | 246 | 56.5% | 0.49% | 10.0% | 10.0% | 13.3% | 0.62 | 95.7% | 11.00 lakh |
| Double seven | Filtered | 2025 | 156 | 56.4% | -0.44% | -6.5% | -6.5% | 9.6% | -0.62 | 64.2% | 9.35 lakh |
| Double seven | Filtered | 2026 | 132 | 61.4% | -0.43% | -10.4% | -10.6% | 20.2% | -0.88 | 60.5% | 8.96 lakh |
| Double seven | Filtered | 2024-26 | 532 | 57.7% | 0.05% | -4.4% | -1.5% | 28.5% | -0.04 | 74.3% | 9.56 lakh |
| RSI(2) | None | 2022-23 | 907 | 62.2% | 0.30% | 29.0% | 18.6% | 21.1% | 1.11 | 96.4% | 12.90 lakh |
| RSI(2) | None | 2024 | 567 | 61.6% | 0.31% | 16.2% | 16.2% | 8.4% | 0.84 | 94.0% | 11.62 lakh |
| RSI(2) | None | 2025 | 520 | 57.7% | -0.38% | -18.0% | -18.1% | 29.6% | -0.90 | 87.0% | 8.20 lakh |
| RSI(2) | None | 2026 | 480 | 55.8% | -0.25% | -16.3% | -16.7% | 21.4% | -0.99 | 91.3% | 8.37 lakh |
| RSI(2) | None | 2024-26 | 1564 | 58.5% | -0.10% | -21.6% | -7.9% | 38.2% | -0.33 | 91.1% | 7.84 lakh |
| RSI(2) | Filtered | 2022-23 | 628 | 61.3% | 0.40% | 25.3% | 16.3% | 13.0% | 1.19 | 70.1% | 12.53 lakh |
| RSI(2) | Filtered | 2024 | 443 | 53.5% | 0.01% | -1.5% | -1.5% | 15.1% | -0.00 | 80.4% | 9.85 lakh |
| RSI(2) | Filtered | 2025 | 271 | 59.4% | -0.17% | -5.2% | -5.3% | 9.8% | -0.41 | 48.9% | 9.48 lakh |
| RSI(2) | Filtered | 2026 | 191 | 52.4% | -0.46% | -10.9% | -11.1% | 11.1% | -1.26 | 40.5% | 8.91 lakh |
| RSI(2) | Filtered | 2024-26 | 905 | 55.0% | -0.14% | -15.8% | -5.6% | 26.0% | -0.38 | 57.0% | 8.42 lakh |
| Cumulative RSI | None | 2022-23 | 835 | 67.9% | 0.62% | 64.6% | 39.6% | 18.4% | 2.12 | 98.2% | 16.46 lakh |
| Cumulative RSI | None | 2024 | 526 | 63.7% | 0.52% | 28.5% | 28.6% | 11.6% | 1.28 | 95.3% | 12.85 lakh |
| Cumulative RSI | None | 2025 | 460 | 58.0% | -0.29% | -14.0% | -14.0% | 23.4% | -0.70 | 90.3% | 8.60 lakh |
| Cumulative RSI | None | 2026 | 423 | 54.8% | -0.34% | -18.0% | -18.4% | 21.9% | -1.05 | 92.9% | 8.20 lakh |
| Cumulative RSI | None | 2024-26 | 1403 | 59.1% | -0.02% | -10.5% | -3.7% | 37.3% | -0.09 | 93.0% | 8.95 lakh |
| Cumulative RSI | Filtered | 2022-23 | 533 | 60.8% | 0.18% | 6.4% | 4.2% | 22.4% | 0.37 | 73.7% | 10.64 lakh |
| Cumulative RSI | Filtered | 2024 | 386 | 57.8% | 0.13% | 4.9% | 4.9% | 12.6% | 0.36 | 82.1% | 10.49 lakh |
| Cumulative RSI | Filtered | 2025 | 244 | 63.5% | 0.36% | 8.7% | 8.7% | 5.3% | 0.89 | 47.7% | 10.87 lakh |
| Cumulative RSI | Filtered | 2026 | 170 | 51.2% | -0.78% | -15.2% | -15.5% | 16.0% | -1.68 | 42.8% | 8.48 lakh |
| Cumulative RSI | Filtered | 2024-26 | 800 | 58.1% | 0.01% | -4.2% | -1.4% | 19.6% | -0.04 | 58.1% | 9.58 lakh |
| Three down closes | None | 2022-23 | 1019 | 64.1% | 0.27% | 29.3% | 18.8% | 21.9% | 1.05 | 98.2% | 12.93 lakh |
| Three down closes | None | 2024 | 622 | 58.8% | 0.10% | 3.7% | 3.7% | 18.5% | 0.28 | 97.0% | 10.37 lakh |
| Three down closes | None | 2025 | 573 | 55.0% | -0.42% | -21.0% | -21.0% | 28.5% | -1.08 | 91.6% | 7.90 lakh |
| Three down closes | None | 2026 | 551 | 59.5% | -0.02% | -5.9% | -6.0% | 18.8% | -0.26 | 94.0% | 9.41 lakh |
| Three down closes | None | 2024-26 | 1736 | 57.9% | -0.10% | -22.9% | -8.4% | 46.1% | -0.33 | 94.4% | 7.71 lakh |
| Three down closes | Filtered | 2022-23 | 589 | 64.3% | 0.54% | 35.4% | 22.5% | 11.5% | 1.72 | 61.9% | 13.54 lakh |
| Three down closes | Filtered | 2024 | 443 | 57.3% | -0.04% | -3.4% | -3.4% | 18.8% | -0.13 | 77.4% | 9.66 lakh |
| Three down closes | Filtered | 2025 | 260 | 60.0% | 0.02% | -0.4% | -0.4% | 9.2% | 0.00 | 42.6% | 9.96 lakh |
| Three down closes | Filtered | 2026 | 181 | 55.2% | -0.38% | -12.9% | -13.2% | 12.9% | -1.52 | 37.8% | 8.71 lakh |
| Three down closes | Filtered | 2024-26 | 884 | 57.7% | -0.09% | -15.3% | -5.4% | 28.3% | -0.39 | 53.0% | 8.47 lakh |

## How the filter was chosen

Averages across the five setups for 2024 and 2025 only.

| Filter | Exit | Win rate | Avg return/trade | Portfolio return per year | Max DD |
|---|---|---|---|---|---|
| None | original | 60.7% | 0.22% | -2.3% | 19.5% |
| None | 10% stop | 59.7% | -0.04% | -16.2% | 25.9% |
| None | max 10 sessions | 58.0% | 0.16% | -2.2% | 19.6% |
| volume | original | 62.8% | 0.71% | -4.7% | 18.6% |
| volume | 10% stop | 61.1% | 0.31% | -18.2% | 23.8% |
| volume | max 10 sessions | 60.4% | 0.58% | -8.9% | 20.4% |
| market200 | original | 61.4% | 0.36% | 3.4% | 11.5% |
| market200 | 10% stop | 60.7% | 0.11% | -6.4% | 15.8% |
| market200 | max 10 sessions | 58.7% | 0.25% | 4.8% | 11.1% |
| market50 | original | 59.3% | 0.05% | -1.3% | 13.3% |
| market50 | 10% stop | 57.8% | -0.37% | -16.1% | 20.8% |
| market50 | max 10 sessions | 56.3% | -0.05% | -2.0% | 14.3% |
| Filtered | original | 62.8% | 0.78% | 1.0% | 11.1% |
| Filtered | 10% stop | 61.7% | 0.42% | -9.7% | 14.5% |
| Filtered | max 10 sessions | 60.3% | 0.65% | -1.9% | 12.5% |
| volume+market50 | original | 58.8% | 0.10% | 0.8% | 10.0% |
| volume+market50 | 10% stop | 57.0% | -0.47% | -11.2% | 15.3% |
| volume+market50 | max 10 sessions | 56.0% | 0.01% | -2.0% | 11.5% |

## NIFTY 500 for comparison

| Period | Total return | Max DD |
|---|---|---|
| 2022-23 | 45.1% | 11.2% |
| 2024 | 15.2% | 10.9% |
| 2025 | 6.7% | 12.9% |
| 2026 | -0.9% | 14.8% |
| 2024-26 | 21.8% | 18.8% |

## Limits

- Portfolio results depend heavily on which signals get bought. Changing only the history before 2024 moves some 2024-26 totals by a few points.
- Many variants were tried on the same data.

## Run

```bash
.env/bin/python -m strategies.research.common.improve
.env/bin/python -m strategies.research.common.allocation
.env/bin/python -m strategies.research.common.universes
.env/bin/python -m strategies.research.common.improve_report
```
