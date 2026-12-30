"""Three lower closes in a row."""

from ...common.indicators import sma, uptrend

TITLE = "Three down closes"
EXPECTED = "55-65%"
RULES = "Close above SMA200 after three lower closes in a row. Exit on a close above SMA5, or after 20 sessions."
OPTIONS = {"max_hold": 20}


def signals(bars):
    down = (bars.close.diff() < 0).astype(int)
    return uptrend(bars) & (down.rolling(3).sum() == 3), bars.close > sma(bars.close, 5)


control = uptrend
