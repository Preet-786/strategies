"""Close outside the lower band, back to the middle."""

from ...common.indicators import sma, uptrend

TITLE = "Bollinger reversion"
EXPECTED = "55-65%"
RULES = "Close above SMA200 and below the lower Bollinger band (20, 2). Exit on a close above SMA20, or after 30 sessions."
OPTIONS = {"max_hold": 30}


def signals(bars):
    mid = sma(bars.close, 20)
    lower = mid - 2 * bars.close.rolling(20).std(ddof=0)
    return uptrend(bars) & (bars.close < lower), bars.close > mid


control = uptrend
