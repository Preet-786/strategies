"""Require two weak days, not one."""

from ...common.indicators import rsi, uptrend

TITLE = "Cumulative RSI"
EXPECTED = "62-72%"
RULES = "Close above SMA200 and the last two RSI(2) values add to less than 35. Exit when RSI(2) exceeds 65, or after 20 sessions."
OPTIONS = {"max_hold": 20}


def signals(bars):
    r = rsi(bars.close)
    return uptrend(bars) & (r.rolling(2).sum() < 35), r > 65


control = uptrend
