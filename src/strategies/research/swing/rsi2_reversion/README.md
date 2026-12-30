# RSI(2) reversion

Close above SMA200 and RSI(2) below 10. Exit on a close above SMA5, or after 20 sessions.

Expected win rate before testing: 60-70%. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 13208 | 58.5% | 4.3 | 2.8% | -3.7% | 0.12% | 0.53% | 1.08 |
| High (>1.5x) | 2783 | 59.7% | 4.4 | 3.2% | -3.9% | 0.37% | 0.77% | 1.23 |
| Low (<1x) | 10825 | 58.8% | 4.2 | 2.7% | -3.6% | 0.14% | 0.54% | 1.10 |
| Control: any uptrend day | 90423 | 48.0% | 2.4 | 2.1% | -2.5% | -0.30% | 0.10% | 0.77 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 6403 | 59.1% | 0.34% |
| Any | 2025 | 3551 | 57.5% | -0.19% |
| Any | 2026 | 3254 | 58.5% | 0.05% |
| High (>1.5x) | 2024 | 1359 | 61.7% | 0.92% |
| High (>1.5x) | 2025 | 751 | 59.5% | -0.12% |
| High (>1.5x) | 2026 | 673 | 55.9% | -0.21% |
| Low (<1x) | 2024 | 5275 | 58.7% | 0.28% |
| Low (<1x) | 2025 | 2882 | 57.9% | -0.14% |
| Low (<1x) | 2026 | 2668 | 60.0% | 0.17% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 139 | 63.7% | 4.1 | 0.31% | 2.7% | 10.3% |
| Win rate | 10 | Any | 254 | 59.1% | 4.4 | -0.20% | -2.1% | 14.4% |
| Win rate | 20 | Any | 468 | 59.8% | 4.3 | -0.10% | -1.0% | 9.4% |
| Return | 5 | Any | 116 | 66.7% | 3.9 | 1.12% | 8.6% | 10.2% |
| Return | 10 | Any | 235 | 63.4% | 4.1 | 0.99% | 7.4% | 7.4% |
| Return | 20 | Any | 493 | 60.8% | 4.2 | 0.55% | 4.1% | 6.2% |
| Win rate | 5 | High (>1.5x) | 26 | 73.5% | 3.8 | 2.76% | 4.9% | 4.5% |
| Win rate | 10 | High (>1.5x) | 60 | 65.2% | 3.8 | 1.34% | 2.7% | 2.3% |
| Win rate | 20 | High (>1.5x) | 106 | 64.9% | 4.0 | 0.98% | 1.7% | 1.7% |
| Return | 5 | High (>1.5x) | 25 | 65.3% | 3.9 | 1.91% | 3.3% | 4.1% |
| Return | 10 | High (>1.5x) | 52 | 66.2% | 4.1 | 1.83% | 3.2% | 2.5% |
| Return | 20 | High (>1.5x) | 117 | 62.4% | 4.0 | 1.10% | 2.1% | 2.4% |
| Win rate | 5 | Low (<1x) | 98 | 65.2% | 3.6 | 1.06% | 7.1% | 5.6% |
| Win rate | 10 | Low (<1x) | 196 | 64.5% | 3.9 | 0.64% | 4.1% | 5.3% |
| Win rate | 20 | Low (<1x) | 378 | 60.4% | 4.1 | 0.28% | 1.6% | 6.9% |
| Return | 5 | Low (<1x) | 99 | 60.1% | 4.2 | 0.13% | 0.6% | 13.7% |
| Return | 10 | Low (<1x) | 202 | 59.6% | 4.3 | 0.27% | 1.7% | 8.7% |
| Return | 20 | Low (<1x) | 400 | 62.0% | 4.1 | 0.46% | 2.4% | 6.0% |

Full tables are in [results](results/).
