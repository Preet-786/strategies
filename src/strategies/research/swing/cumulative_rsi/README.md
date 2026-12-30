# Cumulative RSI

Close above SMA200 and the last two RSI(2) values add to less than 35. Exit when RSI(2) exceeds 65, or after 20 sessions.

Expected win rate before testing: 62-72%. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 13427 | 60.4% | 5.0 | 2.9% | -4.0% | 0.17% | 0.57% | 1.11 |
| High (>1.5x) | 2629 | 62.1% | 5.1 | 3.3% | -4.2% | 0.44% | 0.85% | 1.28 |
| Low (<1x) | 11585 | 60.9% | 4.9 | 2.8% | -3.9% | 0.19% | 0.59% | 1.12 |
| Control: any uptrend day | 74874 | 52.7% | 3.3 | 2.2% | -3.0% | -0.25% | 0.15% | 0.82 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 6469 | 60.9% | 0.42% |
| Any | 2025 | 3648 | 60.9% | -0.10% |
| Any | 2026 | 3310 | 59.0% | -0.03% |
| High (>1.5x) | 2024 | 1310 | 63.8% | 0.94% |
| High (>1.5x) | 2025 | 701 | 64.9% | 0.19% |
| High (>1.5x) | 2026 | 618 | 55.3% | -0.33% |
| Low (<1x) | 2024 | 5573 | 60.8% | 0.38% |
| Low (<1x) | 2025 | 3177 | 61.3% | -0.08% |
| Low (<1x) | 2026 | 2835 | 60.6% | 0.10% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 140 | 60.9% | 5.3 | -0.17% | -2.1% | 20.1% |
| Win rate | 10 | Any | 256 | 59.4% | 5.2 | -0.27% | -2.7% | 12.9% |
| Win rate | 20 | Any | 478 | 60.4% | 5.2 | -0.09% | -1.2% | 9.8% |
| Return | 5 | Any | 132 | 61.0% | 5.4 | 0.24% | 0.9% | 16.3% |
| Return | 10 | Any | 244 | 58.7% | 5.5 | 0.21% | 1.0% | 7.7% |
| Return | 20 | Any | 470 | 61.4% | 5.2 | 0.43% | 2.9% | 7.8% |
| Win rate | 5 | High (>1.5x) | 26 | 64.6% | 5.9 | 0.79% | 1.2% | 6.5% |
| Win rate | 10 | High (>1.5x) | 56 | 63.5% | 5.4 | 0.58% | 1.1% | 4.5% |
| Win rate | 20 | High (>1.5x) | 101 | 61.9% | 5.3 | 0.56% | 0.9% | 3.3% |
| Return | 5 | High (>1.5x) | 24 | 52.1% | 6.1 | 0.73% | 1.1% | 5.1% |
| Return | 10 | High (>1.5x) | 61 | 55.0% | 5.8 | -0.47% | -1.0% | 5.8% |
| Return | 20 | High (>1.5x) | 114 | 61.0% | 5.4 | 0.26% | 0.5% | 2.5% |
| Win rate | 5 | Low (<1x) | 114 | 59.6% | 5.1 | -0.17% | -1.5% | 14.1% |
| Win rate | 10 | Low (<1x) | 222 | 59.6% | 5.0 | -0.28% | -2.2% | 13.2% |
| Win rate | 20 | Low (<1x) | 435 | 61.6% | 4.7 | 0.01% | -0.4% | 7.6% |
| Return | 5 | Low (<1x) | 116 | 57.6% | 5.5 | 0.27% | 0.8% | 13.7% |
| Return | 10 | Low (<1x) | 214 | 55.9% | 5.2 | 0.14% | 0.3% | 10.7% |
| Return | 20 | Low (<1x) | 408 | 60.9% | 5.0 | 0.42% | 2.3% | 6.5% |

Full tables are in [results](results/).
