"""A new six-month high sold at a small target with a wide stop."""

from ...common.indicators import uptrend

TITLE = "Breakout, 6% target"
EXPECTED = "55-65%"
RULES = "Close above the previous 126-session high and above SMA200. Target +6%, stop -12%, or 30 sessions."
OPTIONS = {"max_hold": 30, "target": 0.06, "stop": 0.12}


def signals(bars):
    breakout = bars.close > bars.high.shift().rolling(126).max()
    return uptrend(bars) & breakout, bars.close < 0


control = uptrend
