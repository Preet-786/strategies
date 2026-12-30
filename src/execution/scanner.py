"""Scan the current basket and evaluate held positions with the shared weekly policy."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from strategies.nse_weekly_volume_momentum.strategy import DEFAULT_END, configuration
from utils.backtesting.engine import Position
from utils.backtesting.market import Market
from utils.backtesting.membership import memberships
from utils.backtesting.ranking import monday, ranking
from utils.backtesting.rules import Policy


def completed_sunday(today):
    """Use the most recent Sunday, including today if it is Sunday."""
    day = pd.Timestamp(today)
    return day - pd.Timedelta(days=(day.weekday() + 1) % 7)


def reset_schedule(through):
    months = pd.date_range("2024-02-01", through, freq="6MS")
    return pd.DatetimeIndex(
        [monday(month) for month in months if monday(month) <= through]
    )


def waiting_for_entry(trend_ready: bool, volume_ready: bool) -> str:
    if not trend_ready and not volume_ready:
        return "Waiting for weekly trend and volume"
    if not trend_ready:
        return "Waiting for weekly trend"
    if not volume_ready:
        return "Waiting for volume"
    return "Waiting for entry confirmation"


@dataclass
class Scan:
    market: Market
    policy: Policy
    as_of: date
    week_end: pd.Timestamp
    resets: pd.DatetimeIndex
    opportunities: pd.DataFrame
    ranking_issue: str | None

    @property
    def last_price_date(self):
        return date.fromisoformat(self.market.quality["end"])

    def quote(self, stock_id):
        if stock_id not in self.market.ids:
            return None
        j = self.market.ids.get_loc(stock_id)
        observed = np.flatnonzero(self.market.traded[:, j])
        if not len(observed):
            return None
        i = observed[-1]
        return float(self.market.raw_close[i, j]), self.market.days[i].date()

    def exit_signal(self, trade):
        entered = pd.Timestamp(trade["entry_date"])
        if entered > pd.Timestamp(self.as_of):
            return "Entry date is in the future", None
        resets = self.resets[self.resets > entered]
        reset_signal = (resets[0] - pd.Timedelta(days=1)) if len(resets) else None
        rule_signal, reason = self.weekly_exit(
            trade["stock_id"], entered, float(trade["entry_price"].to_decimal())
        )
        if reset_signal is not None and (
            rule_signal is None or reset_signal <= rule_signal
        ):
            return "Scheduled portfolio reselection", reset_signal.date()
        return reason, rule_signal.date() if rule_signal is not None else None

    def weekly_exit(self, stock_id, entered, raw_fill):
        m = self.market
        if entered > self.week_end:
            return None, "Waiting for the entry week to complete"
        if stock_id not in m.ids or entered not in m.days:
            return None, "Entry price history unavailable"
        i = m.days.get_loc(entered)
        j = m.ids.get_loc(stock_id)
        if not m.traded[i, j]:
            return None, "No valid bar for the entry session"
        adjusted_fill = raw_fill * m.scale[i, j]
        pos = Position(
            i,
            0.0,
            0.0,
            1.0,
            adjusted_fill,
            adjusted_fill,
            0.0,
            adjusted_fill,
            adjusted_fill,
            fill_price=adjusted_fill,
        )
        dates = m.weeks
        highs = m.high[:, j]
        first = m.wi[i]
        last = dates.searchsorted(self.week_end, side="right")
        prior = i
        last_observed = None
        for k in range(first, last):
            n = m.days.searchsorted(dates[k], side="right")
            window = highs[prior:n]
            if np.isfinite(window).any():
                pos.peak = max(pos.peak, float(np.nanmax(window)))
            prior = n
            if not np.isfinite(self.policy.close[k, j]):
                continue
            last_observed = dates[k]
            if self.policy.target(k, j, pos) == 0:
                if pos.exit_reason == "volume":
                    reason = "2× volume profit exit"
                elif self.policy.below[k, j]:
                    reason = "Weekly close below EMA21"
                else:
                    reason = "Weekly close below EMA10 after a 25% gain"
                return dates[k], reason
        if last_observed != self.week_end:
            return None, "Latest completed weekly candle unavailable"
        return None, "Hold"


def load_scan(
    snapshot: Path,
    as_of: date,
    *,
    membership: Path | None = None,
    membership_through: date = DEFAULT_END,
):
    """Use only completed candles and an in-coverage cutoff for the ranking."""
    with TemporaryDirectory() as tmp:
        if membership is None:
            membership = memberships(snapshot, Path(tmp), end=min(DEFAULT_END, as_of))
            membership_through = DEFAULT_END
        cfg = configuration(membership, end=as_of)
        m = Market.load(snapshot, cfg)
    policy = Policy(m, cfg)
    week = completed_sunday(as_of)
    resets = reset_schedule(week + pd.Timedelta(days=1))
    table = pd.DataFrame(
        columns=[
            "Rank",
            "Symbol",
            "Stock ID",
            "Close ₹",
            "Quote date",
            "Weekly EMA10 ₹",
            "Weekly EMA21 ₹",
            "Weekly EMA50 ₹",
            "Price / EMA stack",
            "Weekly RVOL",
            "Entry status",
        ]
    )
    issue = None
    observed = np.flatnonzero((m.days <= week) & m.traded.any(axis=1))
    has_week = len(observed) and m.weeks[m.wi[observed[-1]]] == week
    if not len(resets):
        issue = "No strategy cycle is available for this date."
    elif not has_week:
        issue = (
            f"MongoDB has no market bars for the completed week ending {week.date()}."
        )
    else:
        cutoff = resets[-1] - pd.Timedelta(days=1)
        if cutoff.date() > membership_through:
            issue = f"Membership coverage ends {membership_through}. The new basket needs the {cutoff.date()} cutoff."
        else:
            try:
                selected = ranking(m, cfg, cutoff)
                selected = selected.loc[selected.reason == ""].head(cfg.top_n)
            except ValueError as error:
                issue = str(error)
            else:
                rows = []
                k = m.weeks.get_loc(week)
                end = observed[-1]
                for pick in selected.itertuples():
                    j = int(pick.j)
                    raw = m.raw_close[end, j]
                    close, ema10, ema21, ema50 = (
                        m.w[key].iat[k, j]
                        for key in ("close", "ema10", "ema21", "ema50")
                    )
                    rvol = m.w["rvol"].iat[k, j]
                    if not np.isfinite([close, ema10, ema21, ema50]).all():
                        stack = "Unavailable"
                    else:
                        stack = (
                            "Aligned" if close > ema10 > ema21 > ema50 else "Misaligned"
                        )
                    if not np.isfinite(raw):
                        status = "No quote on signal session"
                    elif not policy.entry[k, j]:
                        status = waiting_for_entry(
                            bool(m.w["entry"].iat[k, j]),
                            rvol > cfg.volume_multiple,
                        )
                    elif raw <= cfg.min_price:
                        status = "Price at or below ₹20"
                    else:
                        status = "Entry signal"
                    rows.append(
                        {
                            "Rank": int(pick.rank),
                            "Symbol": m.symbols.iat[end, j],
                            "Stock ID": m.ids[j],
                            "Close ₹": float(raw),
                            "Quote date": m.days[end].date(),
                            "Weekly EMA10 ₹": float(ema10),
                            "Weekly EMA21 ₹": float(ema21),
                            "Weekly EMA50 ₹": float(ema50),
                            "Price / EMA stack": stack,
                            "Weekly RVOL": float(rvol),
                            "Entry status": status,
                        }
                    )
                table = pd.DataFrame(rows, columns=table.columns)
    return Scan(m, policy, as_of, week, resets, table, issue)
