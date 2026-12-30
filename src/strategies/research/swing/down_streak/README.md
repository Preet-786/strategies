# Three down closes

Close above SMA200 after three lower closes in a row. Exit on a close above SMA5, or after 20 sessions.

Expected win rate before testing: 55-65%. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 15106 | 57.9% | 4.2 | 2.6% | -3.6% | 0.00% | 0.40% | 1.00 |
| High (>1.5x) | 2236 | 60.0% | 4.2 | 3.1% | -3.8% | 0.31% | 0.71% | 1.20 |
| Low (<1x) | 12991 | 58.0% | 4.1 | 2.6% | -3.6% | 0.01% | 0.41% | 1.00 |
| Control: any uptrend day | 90423 | 48.0% | 2.4 | 2.1% | -2.5% | -0.30% | 0.10% | 0.77 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 7311 | 58.7% | 0.19% |
| Any | 2025 | 4031 | 55.8% | -0.34% |
| Any | 2026 | 3764 | 58.8% | 0.01% |
| High (>1.5x) | 2024 | 1131 | 61.1% | 0.71% |
| High (>1.5x) | 2025 | 580 | 60.9% | -0.01% |
| High (>1.5x) | 2026 | 525 | 56.6% | -0.20% |
| Low (<1x) | 2024 | 6280 | 58.5% | 0.16% |
| Low (<1x) | 2025 | 3500 | 55.7% | -0.34% |
| Low (<1x) | 2026 | 3211 | 59.4% | 0.08% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 131 | 56.5% | 4.3 | -0.57% | -5.5% | 25.4% |
| Win rate | 10 | Any | 268 | 55.0% | 4.3 | -0.30% | -3.0% | 17.4% |
| Win rate | 20 | Any | 512 | 55.4% | 4.2 | -0.23% | -2.3% | 12.5% |
| Return | 5 | Any | 162 | 66.2% | 3.8 | 0.95% | 9.5% | 9.0% |
| Return | 10 | Any | 310 | 59.0% | 4.2 | 0.31% | 2.7% | 7.3% |
| Return | 20 | Any | 580 | 62.8% | 4.0 | 0.51% | 4.7% | 6.2% |
| Win rate | 5 | High (>1.5x) | 20 | 48.8% | 4.0 | 0.94% | 1.2% | 2.8% |
| Win rate | 10 | High (>1.5x) | 42 | 57.6% | 4.2 | 0.89% | 1.3% | 1.8% |
| Win rate | 20 | High (>1.5x) | 88 | 56.0% | 4.1 | 0.84% | 1.2% | 1.4% |
| Return | 5 | High (>1.5x) | 20 | 46.4% | 4.9 | 0.19% | 0.2% | 3.8% |
| Return | 10 | High (>1.5x) | 40 | 57.5% | 4.3 | 0.98% | 1.3% | 1.8% |
| Return | 20 | High (>1.5x) | 82 | 59.8% | 4.3 | 0.58% | 0.7% | 2.2% |
| Win rate | 5 | Low (<1x) | 122 | 62.4% | 4.0 | 0.10% | 0.6% | 13.2% |
| Win rate | 10 | Low (<1x) | 222 | 60.8% | 4.1 | 0.02% | -0.0% | 10.1% |
| Win rate | 20 | Low (<1x) | 426 | 61.1% | 4.0 | 0.09% | 0.5% | 7.1% |
| Return | 5 | Low (<1x) | 150 | 65.2% | 3.9 | 0.56% | 4.9% | 11.6% |
| Return | 10 | Low (<1x) | 284 | 63.0% | 3.9 | 0.58% | 5.0% | 7.3% |
| Return | 20 | Low (<1x) | 507 | 60.8% | 3.9 | 0.35% | 2.6% | 8.4% |

Full tables are in [results](results/).
