"""Allocation and signal policies, separate from trade accounting."""

import numpy as np

from .indicators import signals


def choose(m, cfg, ranking, i):
    picked = []
    sectors = {}
    maximum = cfg.watchlist or cfg.top_n
    k = m.wi[i] if i < len(m.days) else len(m.weeks)
    returns = (
        m.w["close"].iloc[max(0, k - 27) : k].pct_change(fill_method=None)
        if cfg.correlation_limit is not None
        else None
    )
    for row in ranking.loc[ranking.reason == ""].itertuples():
        if cfg.sector_limit and sectors.get(row.sector, 0) >= cfg.sector_limit:
            continue
        if returns is not None and picked:
            corr = returns.iloc[:, picked].corrwith(returns.iloc[:, row.j])
            if corr.isna().any() or (corr > cfg.correlation_limit).any():
                continue
        picked.append(row.j)
        sectors[row.sector] = sectors.get(row.sector, 0) + 1
        if len(picked) == maximum:
            break
    return picked


def weights(m, cfg, k, picks):
    if not picks:
        return {}
    w = np.ones(len(picks)) / cfg.top_n
    if cfg.sizing in ("inverse_vol", "risk_parity", "atr"):
        c = m.w["close"].iloc[max(0, k - 26) : k + 1, picks]
        if cfg.sizing == "atr":
            risk = m.w["atr"].iloc[k, picks] / c.iloc[-1]
            x = 1 / risk.to_numpy()
        else:
            cov = (
                c.pct_change(fill_method=None).cov(min_periods=10).fillna(0).to_numpy()
            )
            x = 1 / np.maximum(np.diag(cov), 1e-10) ** 0.5
            if cfg.sizing == "risk_parity":
                # Coordinate descent on 0.5*x'Cov*x - sum(log x).
                cov = cov + np.eye(len(picks)) * 1e-9
                for _ in range(100):
                    prev = x.copy()
                    for j in range(len(x)):
                        a = cov[j, j]
                        b = cov[j] @ x - a * x[j]
                        x[j] = (-b + np.sqrt(b * b + 4 * a)) / (2 * a)
                    if np.max(abs(prev - x)) < 1e-8:
                        break
        x = np.where(np.isfinite(x), x, 0)
        if x.sum() > 0:
            w = x / x.sum()
    return dict(zip(picks, np.minimum(w, cfg.max_weight)))


class Policy:
    def __init__(self, m, cfg):
        self.cfg = cfg
        self.m = m
        self.entry, self.exit = signals(m, cfg)
        self.below = m.w["exit"].to_numpy()
        self.atr = m.w["atr"].to_numpy()
        self.states = m.regime.state.to_numpy()
        self.close = m.w["close"].to_numpy()
        self.fast = m.w["ema10"].to_numpy()

    def volume_sell(self, k, j, pos, normal_sell):
        """Only read data from completed weeks. Reselection remains unconditional."""
        gate = self.cfg.volume_exit
        multiple = self.cfg.exit_volume_multiple
        volume = self.m.w["rvol"].iat[k, j]
        price = self.close[k, j]
        if gate == "confirm":
            if not normal_sell:
                pos.volume_pending = False
                return False
            # Never postpone a second breach, a deep break or a missing volume reading.
            if (
                pos.volume_pending
                or price < self.m.w["ema50"].iat[k, j]
                or not np.isfinite(volume)
                or volume > multiple
            ):
                pos.exit_reason = "confirmed" if pos.volume_pending else "signal"
                return True
            pos.volume_pending = True
            return False
        if normal_sell:
            return True
        if k < 1 or not np.isfinite(volume):
            return False
        down = price < self.close[k - 1, j]
        up = price > self.close[k - 1, j]
        high = volume > multiple
        above_entry = price > pos.fill_price
        if (
            (gate == "fast_break" and high and down and price < self.fast[k, j])
            or (gate == "down" and high and down)
            or (gate == "profit_down" and high and down and above_entry)
            or (gate == "fade" and volume < multiple and down and above_entry)
            or (gate == "surge" and high and up and above_entry)
        ):
            pos.exit_reason = "volume"
            return True
        return False

    def target(self, k, j, pos):
        cfg = self.cfg
        state = self.states[k]
        if cfg.regime and state == "unknown":
            raise ValueError("Missing regime index history")
        if cfg.regime in ("bear_exit", "scaled") and state == "bear":
            return 0.0
        allowed = not (
            (cfg.regime == "bull_only" and state != "bull")
            or (cfg.regime == "block_bear" and state == "bear")
        )
        size = (
            0.5
            if cfg.regime in ("neutral_half", "scaled") and state == "neutral"
            else 1.0
        )
        if cfg.strategy == "ema_rank_and_hold":
            return size if allowed or pos else 0.0
        floor = cfg.hold_fraction if cfg.strategy == "ema_hybrid" else 0.0
        if not allowed:
            floor = 0.0 if not pos else min(floor, pos.fraction)
        if pos:
            normal_sell = (
                self.exit[k, j]
                or pos.triggered
                or (
                    cfg.exit == "profit_lock"
                    and pos.peak >= pos.fill_price * (1 + cfg.take_profit)
                    and self.close[k, j] < self.fast[k, j]
                )
            )
            if cfg.volume_exit:
                if self.volume_sell(k, j, pos, normal_sell):
                    return 0.0
                if normal_sell:
                    return pos.fraction
            elif normal_sell:
                return floor * size
        # Close-confirmed overlays use the actual entry open, excluding friction.
        if (
            pos
            and cfg.exit == "loss_guard"
            and self.close[k, j] <= pos.fill_price * (1 - cfg.trail)
        ):
            return 0.0
        if pos and cfg.exit == "staged" and self.below[k, j]:
            return 0.5 * size
        if pos and cfg.exit == "partial" and pos.booked:
            return 0.5 * size
        if allowed and self.entry[k, j]:
            return size
        if pos:
            return min(pos.fraction, size)
        return floor * size

    def stop(self, k, j, peak, highest_close):
        cfg = self.cfg
        if cfg.exit in ("percent", "partial"):
            return peak * (1 - cfg.trail)
        if cfg.exit in ("atr", "chandelier"):
            anchor = peak if cfg.exit == "chandelier" else highest_close
            return anchor - cfg.atr_multiple * self.atr[k, j]
        return 0.0
