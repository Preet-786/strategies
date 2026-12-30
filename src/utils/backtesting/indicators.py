import numpy as np
import pandas as pd


def indicators(m):
    def group(x):
        return pd.DataFrame(x, index=m.days, columns=m.ids).groupby(m.week_ends)

    h = group(m.high).max()
    l = group(m.low).min()
    c = group(m.close).last()
    v = group(m.volume).sum(min_count=1)
    w = {"open": group(m.open).first(), "high": h, "low": l, "close": c, "volume": v}
    for n in (10, 21, 30, 40, 50):
        w[f"ema{n}"] = c.ewm(span=n, adjust=False, ignore_na=True).mean()
    w["entry"] = (
        (c > w["ema10"])
        & (w["ema10"] > w["ema21"])
        & (w["ema21"] > w["ema50"])
        & (c.notna().cumsum() >= 50)
    )
    w["exit"] = c < w["ema21"]
    for n in (10, 20):
        w[f"vol{n}"] = v.shift().rolling(n).mean()
    w["rvol"] = v / w["vol20"]
    # Scale weekly volume by the number of exchange sessions, including holiday weeks.
    sessions = pd.Series(1, index=m.week_ends).groupby(level=0).sum()
    per_session = v.div(sessions, axis=0)
    w["session_rvol"] = per_session / per_session.shift().rolling(20).mean()
    w["obv"] = (np.sign(c.diff()) * v).fillna(0).cumsum()
    amount = (m.high + m.low + m.close) * m.volume / 3
    w["weekly_vwap"] = group(amount).sum() / v

    def anchored(a):
        return pd.DataFrame(a).groupby(m.days.to_period("M")).cumsum().to_numpy()

    w["monthly_vwap"] = group(anchored(amount) / anchored(m.volume)).last()
    w["high20"] = h.shift().rolling(20).max()
    w["high52"] = h.shift().rolling(52).max()
    prev = c.ffill().shift()
    tr = h.combine(prev, np.fmax) - l.combine(prev, np.fmin)

    def smooth(x):
        return x.ewm(alpha=1 / 14, adjust=False, min_periods=14, ignore_na=True).mean()

    up, down = h.diff(), -l.diff()
    w["atr"] = smooth(tr)
    plus = smooth(up.where((up > down) & (up > 0), 0)) / w["atr"] * 100
    minus = smooth(down.where((down > up) & (down > 0), 0)) / w["atr"] * 100
    w.update(
        plus=plus, minus=minus, adx=smooth(100 * abs(plus - minus) / (plus + minus))
    )
    index = m.indices.reindex(m.days).groupby(m.week_ends).last()
    idx = index.get("NIFTY 500", pd.Series(index=c.index, dtype=float))
    avg = idx.rolling(30).mean()
    regime = pd.DataFrame(
        {
            "index_close": idx,
            "sma30": avg,
            "sma40": idx.rolling(40).mean(),
            "ema10": idx.ewm(span=10, adjust=False).mean(),
            "slope": avg.diff(4),
            "breadth": (c > w["ema50"]).sum(axis=1) / c.count(axis=1),
            "vix": index.get("INDIA VIX", np.nan),
        }
    )
    regime["state"] = np.select(
        [
            avg.shift(4).isna() | idx.isna(),
            (idx > avg) & (avg > avg.shift(4)),
            (idx < avg) & (avg < avg.shift(4)),
        ],
        ["unknown", "bull", "bear"],
        default="neutral",
    )
    return w, regime


def signals(m, cfg):
    w = m.w
    c = w["close"]
    entry = w["entry"].copy()
    for f in cfg.filters:
        if f == "volume":
            ok = w["rvol"] > cfg.volume_multiple
        elif f == "session_volume":
            ok = w["session_rvol"] > cfg.volume_multiple
        elif f == "volume10":
            ok = w["volume"] > w["vol10"] * cfg.volume_multiple
        elif f == "obv4":
            ok = w["obv"].diff(4) > 0
        elif f in ("weekly_vwap", "monthly_vwap", "high20", "high52"):
            ok = c > w[f]
        elif f == "obv":
            ok = w["obv"].diff() > 0
        elif f.endswith("_up"):
            ok = w[f[:-3]].diff(4) > 0
        elif f == "adx":
            ok = w["adx"] > cfg.adx_min
        elif f == "di":
            ok = w["plus"] > w["minus"]
        elif f == "near_high":
            ok = c >= w["high52"] * 0.9
        elif f == "extension":
            ok = c / w["ema21"] - 1 < cfg.extension
        elif f == "separation":
            ok = (w["ema10"] / w["ema21"] - 1 > cfg.separation) & (
                w["ema21"] / w["ema50"] - 1 > cfg.separation
            )
        entry &= ok
    if cfg.exit.startswith("ema"):
        leave = c < w[cfg.exit]
    elif cfg.exit in ("profit_lock", "loss_guard"):
        leave = w["exit"]
    elif cfg.exit in ("double", "double_or_50"):
        leave = w["exit"] & w["exit"].shift(fill_value=False)
        if cfg.exit == "double_or_50":
            leave |= c < w["ema50"]
    elif cfg.exit == "cross":
        diff = w["ema10"] - w["ema21"]
        leave = (diff < 0) & (diff.shift() >= 0)
    elif cfg.exit == "staged":
        leave = c < w["ema50"]
    else:
        leave = pd.DataFrame(False, index=c.index, columns=c.columns)
    return entry.to_numpy(), leave.to_numpy()
