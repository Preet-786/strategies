# Internal bar strength

Close above SMA200, close in the bottom 15% of the day's range and below the previous close. Exit on a close above the previous high, or after 10 sessions.

Expected win rate before testing: 58-68%. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 22145 | 57.0% | 5.2 | 3.3% | -4.6% | -0.11% | 0.29% | 0.95 |
| High (>1.5x) | 3469 | 55.5% | 5.4 | 3.7% | -4.9% | -0.12% | 0.28% | 0.95 |
| Low (<1x) | 17788 | 57.6% | 5.1 | 3.2% | -4.5% | -0.09% | 0.31% | 0.95 |
| Control: any uptrend day | 56007 | 58.6% | 4.6 | 2.9% | -4.6% | -0.22% | 0.18% | 0.89 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 10328 | 57.8% | 0.11% |
| Any | 2025 | 5859 | 54.1% | -0.54% |
| Any | 2026 | 5958 | 58.6% | -0.05% |
| High (>1.5x) | 2024 | 1778 | 58.0% | 0.26% |
| High (>1.5x) | 2025 | 842 | 51.4% | -0.54% |
| High (>1.5x) | 2026 | 849 | 54.1% | -0.49% |
| Low (<1x) | 2024 | 8286 | 57.8% | 0.08% |
| Low (<1x) | 2025 | 4772 | 55.3% | -0.50% |
| Low (<1x) | 2026 | 4730 | 59.7% | 0.04% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 182 | 55.6% | 5.3 | -0.08% | -1.2% | 19.5% |
| Win rate | 10 | Any | 376 | 57.5% | 5.0 | 0.06% | 0.5% | 14.8% |
| Win rate | 20 | Any | 813 | 57.9% | 5.0 | 0.18% | 2.3% | 12.8% |
| Return | 5 | Any | 219 | 58.1% | 5.1 | 0.00% | -0.9% | 25.0% |
| Return | 10 | Any | 440 | 57.0% | 5.2 | -0.18% | -3.3% | 25.3% |
| Return | 20 | Any | 840 | 56.1% | 5.2 | -0.29% | -4.4% | 25.8% |
| Win rate | 5 | High (>1.5x) | 30 | 56.8% | 4.8 | 0.75% | 1.1% | 6.4% |
| Win rate | 10 | High (>1.5x) | 56 | 62.9% | 4.5 | 1.20% | 2.0% | 2.9% |
| Win rate | 20 | High (>1.5x) | 112 | 56.9% | 5.0 | 0.48% | 0.6% | 3.5% |
| Return | 5 | High (>1.5x) | 29 | 56.8% | 4.9 | -0.11% | -0.9% | 9.6% |
| Return | 10 | High (>1.5x) | 56 | 59.3% | 5.5 | -0.36% | -1.0% | 7.0% |
| Return | 20 | High (>1.5x) | 124 | 60.7% | 5.1 | 0.64% | 1.1% | 4.2% |
| Win rate | 5 | Low (<1x) | 169 | 61.9% | 4.9 | 0.55% | 5.8% | 10.1% |
| Win rate | 10 | Low (<1x) | 326 | 59.0% | 5.1 | 0.27% | 2.5% | 10.9% |
| Win rate | 20 | Low (<1x) | 601 | 60.1% | 5.0 | 0.29% | 2.7% | 7.1% |
| Return | 5 | Low (<1x) | 160 | 55.7% | 5.5 | -0.37% | -4.5% | 23.3% |
| Return | 10 | Low (<1x) | 348 | 56.3% | 5.2 | -0.26% | -3.5% | 17.2% |
| Return | 20 | Low (<1x) | 714 | 57.7% | 5.1 | -0.13% | -1.8% | 14.9% |

Full tables are in [results](results/).
