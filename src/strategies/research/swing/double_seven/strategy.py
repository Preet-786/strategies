"""Buy a seven-day closing low, sell a seven-day closing high."""

from ...common.indicators import uptrend

TITLE = "Double seven"
EXPECTED = "60-70%"
RULES = "Close above SMA200 and at a 7-session closing low. Exit at a 7-session closing high, or after 30 sessions."
OPTIONS = {"max_hold": 30}


def signals(bars):
    c = bars.close
    return uptrend(bars) & (c <= c.rolling(7).min()), c >= c.rolling(7).max()


control = uptrend
