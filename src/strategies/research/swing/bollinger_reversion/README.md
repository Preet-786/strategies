# Bollinger reversion

Close above SMA200 and below the lower Bollinger band (20, 2). Exit on a close above SMA20, or after 30 sessions.

Expected win rate before testing: 55-65%. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 3859 | 65.1% | 13.5 | 5.2% | -7.3% | 0.87% | 1.27% | 1.34 |
| High (>1.5x) | 1564 | 65.5% | 13.6 | 6.0% | -7.0% | 1.49% | 1.90% | 1.61 |
| Low (<1x) | 2672 | 65.5% | 13.6 | 5.1% | -7.2% | 0.84% | 1.24% | 1.34 |
| Control: any uptrend day | 94635 | 44.8% | 2.5 | 2.1% | -2.2% | -0.29% | 0.11% | 0.77 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 1884 | 69.9% | 1.92% |
| Any | 2025 | 1021 | 59.2% | -0.81% |
| Any | 2026 | 954 | 62.3% | 0.58% |
| High (>1.5x) | 2024 | 802 | 73.1% | 3.24% |
| High (>1.5x) | 2025 | 387 | 56.6% | -0.95% |
| High (>1.5x) | 2026 | 375 | 58.4% | 0.27% |
| Low (<1x) | 2024 | 1281 | 68.5% | 1.51% |
| Low (<1x) | 2025 | 743 | 60.8% | -0.35% |
| Low (<1x) | 2026 | 648 | 65.0% | 0.88% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 34 | 63.9% | 13.7 | 0.73% | 1.4% | 15.4% |
| Win rate | 10 | Any | 73 | 64.4% | 13.7 | 0.42% | 0.9% | 8.2% |
| Win rate | 20 | Any | 145 | 68.2% | 12.6 | 1.34% | 3.2% | 4.8% |
| Return | 5 | Any | 33 | 69.7% | 13.2 | 1.21% | 2.5% | 12.7% |
| Return | 10 | Any | 74 | 68.1% | 13.0 | 1.12% | 2.6% | 7.8% |
| Return | 20 | Any | 146 | 68.8% | 12.6 | 1.73% | 4.3% | 5.4% |
| Win rate | 5 | High (>1.5x) | 12 | 54.2% | 14.7 | 0.99% | 0.8% | 5.4% |
| Win rate | 10 | High (>1.5x) | 24 | 62.2% | 13.7 | 1.62% | 1.3% | 4.0% |
| Win rate | 20 | High (>1.5x) | 46 | 71.4% | 12.7 | 2.58% | 2.0% | 2.2% |
| Return | 5 | High (>1.5x) | 12 | 69.3% | 11.6 | 3.54% | 2.8% | 4.4% |
| Return | 10 | High (>1.5x) | 24 | 62.2% | 14.0 | 1.52% | 1.3% | 3.8% |
| Return | 20 | High (>1.5x) | 44 | 70.1% | 12.8 | 2.49% | 1.8% | 2.2% |
| Win rate | 5 | Low (<1x) | 28 | 61.8% | 14.4 | 0.94% | 1.6% | 9.0% |
| Win rate | 10 | Low (<1x) | 57 | 69.2% | 12.8 | 1.63% | 3.1% | 4.7% |
| Win rate | 20 | Low (<1x) | 102 | 65.8% | 13.3 | 0.59% | 1.0% | 4.7% |
| Return | 5 | Low (<1x) | 25 | 59.9% | 14.0 | 1.46% | 2.3% | 8.2% |
| Return | 10 | Low (<1x) | 49 | 67.2% | 12.8 | 1.95% | 3.2% | 4.0% |
| Return | 20 | Low (<1x) | 101 | 66.3% | 13.1 | 1.24% | 2.1% | 3.4% |

Full tables are in [results](results/).
