"""Indicators on one stock's own trading bars."""


def sma(series, days):
    return series.rolling(days).mean()


def rsi(close, days=2):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / days, adjust=False, min_periods=days).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / days, adjust=False, min_periods=days).mean()
    total = gain + loss
    return (100 * gain / total).where(total != 0, 50).where(total.notna())


def uptrend(bars):
    return bars.close > sma(bars.close, 200)
