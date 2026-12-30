"""Daily close signals for the NSE swing research."""

import pandas as pd


def build_signals(m):
    close = pd.DataFrame(m.close)
    open_ = pd.DataFrame(m.open)
    low = pd.DataFrame(m.low)
    high = pd.DataFrame(m.high)
    volume = pd.DataFrame(m.volume)
    ema20 = close.ewm(span=20, adjust=False, min_periods=20, ignore_na=True).mean()
    ema50 = close.ewm(span=50, adjust=False, min_periods=50, ignore_na=True).mean()
    sma200 = close.rolling(200).mean()
    prior_high = high.shift().rolling(126).max()

    # Wilder smoothing with a two-change SMA seed on each stock's trading bars.
    def rsi2(series):
        delta = series.dropna().diff().dropna()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        seed = pd.DataFrame({"gain": gain, "loss": loss})
        initial = seed.iloc[:2].rolling(2).mean().iloc[1:]
        avg = pd.concat([initial, seed.iloc[2:]]).ewm(alpha=0.5, adjust=False).mean()
        total = avg.gain + avg.loss
        return (100 * avg.gain / total).where(total != 0, 50).reindex(series.index)

    rsi = close.apply(rsi2)
    weekly_bull = m.w["entry"].to_numpy()[m.wi.clip(min=1) - 1]
    # Map weekly data to the next week, then use the Friday close directly
    # once the signal session belongs to a week that has ended by execution.
    weekly_entry = (low <= ema20) & (close > ema20) & (close > open_)
    engulf = (
        (close.shift() < open_.shift())
        & (close > open_)
        & (open_ <= close.shift())
        & (close >= open_.shift())
    )
    signals = {
        "ema50_pullback": (
            (ema50 > ema50.shift(10)) & (low <= ema50) & (close > ema50) & (close > open_),
            close < ema50,
        ),
        "six_month_breakout": (close > prior_high, close < ema50),
        "weekly_trend_daily_entry": (weekly_entry, close < ema20),
        "bullish_engulfing": (engulf & (close > sma200), close < ema20),
        "rsi2_sma5_exit": ((rsi < 10) & (close > sma200), close > close.rolling(5).mean()),
        "rsi2_rsi70_exit": ((rsi < 10) & (close > sma200), rsi > 70),
    }
    result = {
        name: (entry.to_numpy() & m.traded, exit_.to_numpy() & m.traded)
        for name, (entry, exit_) in signals.items()
    }
    # Gate using the last completed exchange week as of the execution open.
    # On the first session of a week this can be the signal session's own week.
    entry, exit_ = result["weekly_trend_daily_entry"]
    entry[:-1] &= weekly_bull[1:]
    relative_volume = (volume / volume.shift().rolling(20).mean()).to_numpy()
    return result, relative_volume > 1.25
