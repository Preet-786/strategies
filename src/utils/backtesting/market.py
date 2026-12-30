"""Daily arrays indexed by session and stable stockId, weekly data indexed by Sunday."""

import json

import numpy as np
import pandas as pd

from utils.market_data import INDICES


def week(day):
    return day.to_period("W-SUN").end_time.normalize()


def completed(day):
    return week(day + pd.Timedelta(days=1)) - pd.Timedelta(days=7)


def local_dates(dates):
    return (
        pd.to_datetime(dates, utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .dt.normalize()
    )


def dated_table(path, *, membership=False):
    if not path:
        return None
    df = pd.read_csv(path, dtype={"stockId": str}, parse_dates=["date"])
    keys = ["date", "stockId"]
    if membership:
        keys.append("universe")
    if df.duplicated(keys).any():
        raise ValueError(f"Duplicate effective dates: {path}")
    return df.sort_values("date")


class Market:
    @classmethod
    def load(cls, folder, cfg):
        stocks = pd.read_parquet(folder / "prices.parquet")
        events = pd.read_parquet(folder / "actions.parquet")
        indices = pd.read_parquet(folder / "indices.parquet")
        return cls(
            stocks,
            events,
            indices,
            cfg,
            json.loads((folder / "source.json").read_text()),
        )

    def __init__(self, d, events, indices, cfg, source=None):
        d["date"] = local_dates(d.date)
        if cfg.end:
            d = d[d.date <= pd.Timestamp(cfg.end)].copy()
        if d.empty:
            raise ValueError("No daily bars through requested cutoff")
        events = events.copy()
        events["exDate"] = local_dates(events.exDate)
        events = events[events.exDate <= d.date.max()]
        self.indices = indices.loc[: d.date.max()]
        self.source = source or {}
        days = pd.DatetimeIndex(d.date.unique()).sort_values()
        idxdays = (
            self.indices.get("NIFTY 500", pd.Series(dtype=float))
            .dropna()
            .loc[days[0] :]
            .index
        )
        self.days = days.union(idxdays) if len(idxdays) else days
        self.ids = pd.Index(sorted(d.stockId.unique()))
        self.membership = dated_table(cfg.membership, membership=True)
        self.classes = dated_table(cfg.classifications)
        distributions = dated_table(cfg.distributions)
        self.cashflows = {}
        self.terminal = {}
        dup = d.duplicated(["stockId", "date"], keep=False)
        bars = d[["open", "high", "low", "close"]]
        bad = (bars.min(axis=1) <= 0) | ~np.isfinite(bars).all(axis=1)
        broken = (d.high < bars.max(axis=1)) | (d.low > bars.min(axis=1))
        zero = ~(d.volume > 0)
        self.quality = {
            "rows": len(d),
            "stock_ids": len(self.ids),
            "start": str(days[0].date()),
            "end": str(days[-1].date()),
            "duplicate_rows": int(dup.sum()),
            "invalid_prices": int(bad.sum()),
            "invalid_ohlc": int(broken.sum()),
            "zero_volume": int(zero.sum()),
            "actions": events.actionType.value_counts().to_dict(),
            "index_only_sessions": [str(x.date()) for x in idxdays.difference(days)]
            if len(idxdays)
            else [],
            "unavailable_indices": sorted(
                (set(INDICES) | {"NIFTY 500 TRI"}) - set(indices)
            ),
            "limitations": [
                "Database may omit delisted securities and some trading days. No ISIN or delivery data.",
                "No inferred cash entitlement from action text. Only supplied distributions are booked.",
                "No verified security type beyond series. Gaps and prolonged inactivity require review.",
                "Historical index membership and classifications require effective-dated files.",
            ],
        }
        valid = d.loc[~(bad | broken | zero | dup)].sort_values(["date", "stockId"])
        i = self.days.get_indexer(valid.date)
        j = self.ids.get_indexer(valid.stockId)
        shape = (len(self.days), len(self.ids))

        def matrix(column):
            a = np.full(shape, np.nan)
            a[i, j] = valid[column]
            return a

        self.scale = matrix("adjFactor")
        if not (self.scale[i, j] > 0).all():
            raise ValueError("Invalid stored adjFactor")
        if distributions is not None:
            for r in distributions.itertuples():
                if r.date > days[-1]:
                    continue
                t = self.days.get_loc(r.date)
                s = self.ids.get_loc(r.stockId)
                dest = self.terminal if r.terminal else self.cashflows
                factor = self.scale[: t + 1, s]
                factor = factor[np.isfinite(factor)]
                if not len(factor) or r.cash_per_share < 0:
                    raise ValueError("Invalid distribution")
                dest.setdefault(t, {})[s] = r.cash_per_share * factor[-1]
        self.raw_open = matrix("open")
        self.raw_close = matrix("close")
        self.open = self.raw_open * self.scale
        self.close = self.raw_close * self.scale
        self.high = matrix("high") * self.scale
        self.low = matrix("low") * self.scale
        self.volume = matrix("volume") / self.scale
        self.series = np.full(shape, "", dtype="U2")
        self.series[i, j] = valid.series
        vals = np.full(shape, None, dtype=object)
        vals[i, j] = valid.symbol
        self.symbols = pd.DataFrame(vals, index=self.days, columns=self.ids).ffill()
        self.mark = pd.DataFrame(self.close).ffill().to_numpy()
        self.traded = np.isfinite(self.close)
        self.turnover = (
            pd.DataFrame(matrix("turnover"))
            .fillna(pd.DataFrame(self.close * self.volume))
            .rolling(20, min_periods=10)
            .mean()
            .to_numpy()
        )
        gap = self.open[1:] / self.mark[:-1] - 1
        jumps = np.isfinite(gap) & (abs(gap) > 0.25)
        t, s = np.where(jumps)
        self.gaps = pd.DataFrame(
            {
                "date": self.days[t + 1],
                "stockId": self.ids[s],
                "symbol": vals[t + 1, s],
                "gap": gap[t, s],
            }
        )
        live = self.traded.cumsum(0) > 0
        missing = live & ~self.traded
        no_trade = pd.DataFrame(missing).rolling(10).sum().eq(10)
        unchanged = pd.DataFrame(self.close).diff().eq(0).rolling(5).sum().eq(5)
        changed = (self.symbols != self.symbols.shift()) & self.symbols.shift().notna()
        self.quality.update(
            gaps_over_25pct=len(t),
            missing_sessions_after_first=int(missing.sum()),
            inactive_10_sessions=int(no_trade.any().sum()),
            stale_5_sessions=int(unchanged.any().sum()),
            symbol_changes=int(changed.sum().sum()),
        )
        self.week_ends = self.days.to_period("W-SUN").end_time.normalize()
        self.weeks = self.week_ends.unique()
        self.wi = self.weeks.get_indexer(self.week_ends)
        self.new_week = np.r_[True, np.diff(self.wi) > 0]
        self.week_start = np.flatnonzero(self.new_week)
        from .indicators import indicators

        self.w, self.regime = indicators(self)
        self.history = self.w["close"].notna().cumsum().to_numpy()

    def labels(self, day):
        if self.classes is None:
            return pd.DataFrame(
                {"sector": "Unknown", "segment": "Unknown"}, index=self.ids
            )
        return (
            self.classes.loc[self.classes.date <= day]
            .drop_duplicates("stockId", keep="last")
            .set_index("stockId")
            .reindex(self.ids)
            .fillna("Unknown")
        )

    def members(self, cfg, day):
        if cfg.universe == "ALL":
            return np.ones(len(self.ids), dtype=bool)
        table = self.membership
        past = table[(table.universe == cfg.universe) & (table.date <= day)]
        if past.empty:
            raise ValueError(f"No {cfg.universe} snapshot on or before {day}")
        return self.ids.isin(past[past.date == past.date.max()].stockId)
