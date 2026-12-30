"""Buy a sharp two-day oversold reading inside a long uptrend."""

from ...common.indicators import rsi, sma, uptrend

TITLE = "RSI(2) reversion"
EXPECTED = "60-70%"
RULES = "Close above SMA200 and RSI(2) below 10. Exit on a close above SMA5, or after 20 sessions."
OPTIONS = {"max_hold": 20}


def signals(bars):
    return uptrend(bars) & (rsi(bars.close) < 10), bars.close > sma(bars.close, 5)


control = uptrend
