"""A downside opening gap fully recovered by the close in a long-term uptrend."""

from ...common.indicators import uptrend

TITLE = "Gap-down recovery"
EXPECTED = "Unestablished"
RULES = "Above SMA200, open at least 2% below the previous close and close back at or above it. Hold five sessions."
OPTIONS = {"max_hold": 5}


def signals(bars):
    previous = bars.close.shift()
    entry = uptrend(bars) & (bars.open <= previous * 0.98) & (bars.close >= previous)
    return entry, bars.close.isna()  # Valid price bars exit only on the holding limit.


control = uptrend
