"""Bullish candlestick patterns on one stock's daily bars. Each is true on its last candle."""

import pandas as pd


def detect(bars):
    """Return {name: (signal, candles in the pattern)}."""
    o, h, l, c = bars.open, bars.high, bars.low, bars.close
    body, span = (c - o).abs(), h - l
    upper, lower = h - pd.concat([o, c], axis=1).max(axis=1), pd.concat([o, c], axis=1).min(axis=1) - l
    bull, bear = c > o, c < o
    usual = body.rolling(10).mean().shift()
    long_body = body > usual

    def fell(candles):
        """The five sessions before the pattern started were down."""
        return c.shift(candles) < c.shift(candles + 5)

    o1, c1, o2, c2 = o.shift(), c.shift(), o.shift(2), c.shift(2)
    bear1, bear2 = bear.shift(fill_value=False), bear.shift(2, fill_value=False)
    bull1, bull2 = bull.shift(fill_value=False), bull.shift(2, fill_value=False)
    long1, long2 = long_body.shift(fill_value=False), long_body.shift(2, fill_value=False)

    harami = bear1 & long1 & bull & (o > c1) & (c < o1)
    star = (
        bear2 & long2
        & (body.shift() < 0.5 * body.shift(2))
        & (pd.concat([o1, c1], axis=1).max(axis=1) <= c2 + 0.1 * body.shift(2))
        & bull & (c > (o2 + c2) / 2)
    )
    soldiers = (
        bull & bull1 & bull2 & long_body & long1 & long2
        & (c > c1) & (c1 > c2)
        & o.between(o1, c1) & o1.between(o2, c2)
        & (upper <= 0.3 * body) & (upper.shift() <= 0.3 * body.shift()) & (upper.shift(2) <= 0.3 * body.shift(2))
    )
    inside = (h1 := h.shift()) <= h.shift(2)
    inside &= l.shift() >= l.shift(2)
    found = {
        "hammer": (fell(1) & (body > 0) & (lower >= 2 * body) & (upper <= 0.15 * span), 1),
        "inverted_hammer": (fell(1) & (body > 0) & (upper >= 2 * body) & (lower <= 0.15 * span), 1),
        "dragonfly_doji": (fell(1) & (span > 0) & (body <= 0.1 * span) & (lower >= 0.6 * span) & (upper <= 0.1 * span), 1),
        "bullish_marubozu": (bull & (body >= 0.9 * span) & (body >= 1.5 * usual), 1),
        "bullish_engulfing": (fell(2) & bear1 & bull & (o <= c1) & (c >= o1) & (body > body.shift()), 2),
        "piercing_line": (fell(2) & bear1 & long1 & bull & (o < c1) & (c > (o1 + c1) / 2) & (c < o1), 2),
        "bullish_harami": (fell(2) & harami, 2),
        "tweezer_bottom": (fell(2) & bear1 & bull & ((l / l.shift() - 1).abs() <= 0.002), 2),
        "gap_up": (bull & (l > h1), 2),
        "morning_star": (fell(3) & star, 3),
        "three_white_soldiers": (soldiers, 3),
        "three_inside_up": (fell(3) & harami.shift(fill_value=False) & bull & (c > o2), 3),
        "inside_bar_breakout": (inside & (c > h.shift(2)), 3),
    }
    return {name: (signal.fillna(False).to_numpy(bool), n) for name, (signal, n) in found.items()}
