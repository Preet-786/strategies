"""Internal bar strength: where the close sits inside the day's range."""

from ...common.indicators import uptrend

TITLE = "Internal bar strength"
EXPECTED = "58-68%"
RULES = "Close above SMA200, close in the bottom 15% of the day's range and below the previous close. Exit on a close above the previous high, or after 10 sessions."
OPTIONS = {"max_hold": 10}


def signals(bars):
    span = (bars.high - bars.low).where(lambda x: x > 0)
    ibs = (bars.close - bars.low) / span
    entry = uptrend(bars) & (ibs < 0.15) & (bars.close < bars.close.shift())
    return entry, bars.close > bars.high.shift()


control = uptrend
