"""Weekly market states from index closes. Read after the week has finished."""

import numpy as np
import pandas as pd

INDEXES = {
    "Nifty 500": "NIFTY 500",
    "Midcap 150": "NIFTY MIDCAP 150",
    "Smallcap 250": "NIFTY SMALLCAP 250",
    "Microcap 250": "NIFTY MICROCAP 250",
}


def weekly_states(m, close):
    """bull / neutral / bear for each market week, under three definitions."""
    close = close.dropna()
    ends = close.index.to_period("W-SUN").end_time.normalize()

    def by_week(daily):
        return daily.groupby(ends).last().reindex(m.weeks).ffill()

    week = by_week(close)
    slow = close.groupby(ends).last().rolling(30).mean()
    slope = slow.diff(4).reindex(m.weeks).ffill()
    slow = slow.reindex(m.weeks).ffill()
    trend = np.select(
        [(week > slow) & (slope > 0), (week < slow) & (slope < 0)],
        ["bull", "bear"],
        default="neutral",
    )
    out = {"30-week trend": trend}
    for days in (200, 50):
        above = by_week((close > close.rolling(days).mean()).astype(float))
        out[f"above SMA{days}"] = np.where(above > 0.5, "bull", "bear")
    return {k: pd.Series(v, index=m.weeks) for k, v in out.items()}
