"""A strong stock that has pulled back, sold at a small target."""

from ...common.indicators import sma

TITLE = "Momentum dip, 8% target"
EXPECTED = "55-65%"
RULES = "Up more than 30% over 126 sessions, above SMA100, at least 8% below the 20-session high, closing up on the day. Target +8%, stop -12%, or 30 sessions."
OPTIONS = {"max_hold": 30, "target": 0.08, "stop": 0.12}


def trend(bars):
    c = bars.close
    return (c > c.shift(126) * 1.3) & (c > sma(c, 100))


def signals(bars):
    c = bars.close
    dip = c <= bars.high.rolling(20).max() * 0.92
    return trend(bars) & dip & (c > c.shift()), c < 0


control = trend
