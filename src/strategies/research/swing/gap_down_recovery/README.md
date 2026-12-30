# Gap-down recovery

Above SMA200, open at least 2% below the previous close and close back at or above it. Hold five sessions.

The test used a five-session holding period and a 2% opening gap chosen before the run. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

| Signal-day volume | Trades | Win rate | Sessions held | Avg win | Avg loss | Avg trade | Before cost | Profit factor |
|---|---|---|---|---|---|---|---|---|
| Any | 969 | 47.7% | 5.0 | 5.0% | -4.8% | -0.14% | 0.26% | 0.95 |
| High (>1.5x) | 326 | 42.9% | 5.0 | 5.9% | -5.1% | -0.37% | 0.03% | 0.87 |
| Low (<1x) | 462 | 50.9% | 5.0 | 4.6% | -4.7% | 0.04% | 0.44% | 1.02 |
| Control: any uptrend day | 50246 | 44.9% | 5.0 | 4.3% | -3.9% | -0.24% | 0.16% | 0.89 |

## By entry year

| Volume | Year | Trades | Win rate | Avg trade |
|---|---|---|---|---|
| Any | 2024 | 445 | 51.2% | 0.73% |
| Any | 2025 | 285 | 39.6% | -1.49% |
| Any | 2026 | 239 | 50.6% | -0.13% |
| High (>1.5x) | 2024 | 155 | 43.2% | 0.58% |
| High (>1.5x) | 2025 | 80 | 40.0% | -2.42% |
| High (>1.5x) | 2026 | 91 | 45.1% | -0.18% |
| Low (<1x) | 2024 | 209 | 58.9% | 1.08% |
| Low (<1x) | 2025 | 154 | 40.9% | -1.00% |
| Low (<1x) | 2026 | 99 | 49.5% | -0.55% |

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

| Ranked by | n | Volume | Trades | Win rate | Sessions held | Avg trade | CAGR | Max DD |
|---|---|---|---|---|---|---|---|---|
| Win rate | 5 | Any | 21 | 31.0% | 5.0 | -2.28% | -3.3% | 11.4% |
| Win rate | 10 | Any | 37 | 39.1% | 5.0 | -1.13% | -1.4% | 7.8% |
| Win rate | 20 | Any | 50 | 40.9% | 5.0 | -0.87% | -0.7% | 3.7% |
| Return | 5 | Any | 26 | 36.4% | 5.0 | -1.59% | -2.9% | 11.0% |
| Return | 10 | Any | 40 | 42.4% | 5.0 | -0.07% | -0.2% | 5.4% |
| Return | 20 | Any | 50 | 40.9% | 5.0 | -0.92% | -0.8% | 3.9% |
| Win rate | 5 | High (>1.5x) | 0 | 0.0% | 5.0 | -2.48% | -0.1% | 1.6% |
| Win rate | 10 | High (>1.5x) | 0 | 0.0% | 5.0 | -2.48% | -0.0% | 0.8% |
| Win rate | 20 | High (>1.5x) | 0 | 0.0% | 5.0 | -2.48% | -0.0% | 0.4% |
| Return | 5 | High (>1.5x) | 0 | 0.0% | 5.0 | -2.48% | -0.1% | 1.6% |
| Return | 10 | High (>1.5x) | 0 | 0.0% | 5.0 | -2.48% | -0.0% | 0.8% |
| Return | 20 | High (>1.5x) | 0 | 0.0% | 5.0 | -2.48% | -0.0% | 0.4% |
| Win rate | 5 | Low (<1x) | 4 | 29.2% | 5.0 | -7.48% | -1.8% | 5.8% |
| Win rate | 10 | Low (<1x) | 4 | 36.7% | 5.0 | -6.70% | -0.9% | 3.2% |
| Win rate | 20 | Low (<1x) | 4 | 36.7% | 5.0 | -6.70% | -0.4% | 1.6% |
| Return | 5 | Low (<1x) | 4 | 29.2% | 5.0 | -7.48% | -1.8% | 5.8% |
| Return | 10 | Low (<1x) | 4 | 36.7% | 5.0 | -6.70% | -0.9% | 3.2% |
| Return | 20 | Low (<1x) | 4 | 36.7% | 5.0 | -6.70% | -0.4% | 1.6% |

Full tables are in [results](results/).

The top-five basket ranked by prior return and refreshed every six months won 8 of 23 closed trades (34.8%) with −2.19% CAGR. The high-volume version had zero closed trades. Demergers and missing delisted stocks carry the same limitations as the main eight-setup study.

Reproduce from the repository root with `.env/bin/python -m strategies.research.common.run gap_down_recovery`.
