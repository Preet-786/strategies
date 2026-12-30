# Double seven

Close above SMA200 and at a 7-session closing low. Exit at a 7-session closing high, or after 30 sessions.

Expected win rate before testing: 60-70%. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 15187 | 62.5% | 9.3 | 4.1% | -5.7% | 0.40% | 0.81% | 1.19 |
| High (>1.5x) | 3935 | 62.7% | 9.7 | 4.7% | -5.6% | 0.89% | 1.29% | 1.43 |
| Low (<1x) | 13423 | 63.0% | 9.2 | 3.9% | -5.6% | 0.36% | 0.77% | 1.18 |
| Control: any uptrend day | 49318 | 61.7% | 5.8 | 2.5% | -4.5% | -0.14% | 0.26% | 0.92 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 7291 | 63.6% | 0.83% |
| Any | 2025 | 4078 | 61.3% | -0.21% |
| Any | 2026 | 3818 | 61.5% | 0.26% |
| High (>1.5x) | 2024 | 1960 | 66.7% | 1.76% |
| High (>1.5x) | 2025 | 1011 | 59.1% | -0.03% |
| High (>1.5x) | 2026 | 964 | 58.3% | 0.06% |
| Low (<1x) | 2024 | 6397 | 63.6% | 0.65% |
| Low (<1x) | 2025 | 3642 | 61.9% | -0.18% |
| Low (<1x) | 2026 | 3384 | 63.3% | 0.41% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 142 | 70.8% | 9.2 | 1.17% | 9.8% | 18.6% |
| Win rate | 10 | Any | 296 | 65.8% | 9.4 | 0.52% | 4.0% | 14.5% |
| Win rate | 20 | Any | 598 | 64.5% | 9.6 | 0.27% | 1.7% | 15.1% |
| Return | 5 | Any | 163 | 65.4% | 9.0 | 1.61% | 17.8% | 14.4% |
| Return | 10 | Any | 310 | 64.6% | 9.3 | 0.96% | 8.9% | 15.4% |
| Return | 20 | Any | 596 | 63.3% | 9.4 | 0.70% | 6.1% | 15.0% |
| Win rate | 5 | High (>1.5x) | 36 | 68.0% | 10.7 | 0.66% | 1.5% | 11.2% |
| Win rate | 10 | High (>1.5x) | 64 | 66.7% | 10.4 | 1.60% | 3.4% | 7.2% |
| Win rate | 20 | High (>1.5x) | 141 | 66.2% | 10.5 | 1.13% | 2.6% | 3.9% |
| Return | 5 | High (>1.5x) | 40 | 66.1% | 10.2 | 0.54% | -0.2% | 11.2% |
| Return | 10 | High (>1.5x) | 68 | 68.4% | 9.6 | 1.19% | 1.9% | 7.9% |
| Return | 20 | High (>1.5x) | 160 | 62.6% | 10.1 | 0.61% | 1.2% | 6.3% |
| Win rate | 5 | Low (<1x) | 118 | 66.4% | 9.7 | 0.49% | 2.6% | 20.8% |
| Win rate | 10 | Low (<1x) | 237 | 64.6% | 9.8 | 0.47% | 1.8% | 14.3% |
| Win rate | 20 | Low (<1x) | 497 | 62.9% | 9.4 | 0.40% | 2.0% | 12.8% |
| Return | 5 | Low (<1x) | 125 | 61.2% | 9.7 | 0.15% | -0.2% | 15.8% |
| Return | 10 | Low (<1x) | 246 | 62.7% | 9.4 | 0.49% | 3.1% | 11.4% |
| Return | 20 | Low (<1x) | 518 | 63.1% | 9.2 | 0.50% | 3.4% | 13.3% |

Full tables are in [results](results/).
