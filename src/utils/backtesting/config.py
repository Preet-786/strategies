from datetime import date
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeFloat,
    PositiveFloat,
    PositiveInt,
    model_validator,
)


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Charges(Model):
    effective: date
    brokerage: NonNegativeFloat = 0
    exchange: NonNegativeFloat = 0
    sebi: NonNegativeFloat = 0
    gst: NonNegativeFloat = 0
    stamp: NonNegativeFloat = 0
    buy_stt: NonNegativeFloat = 0
    sell_stt: NonNegativeFloat = 0
    dp: NonNegativeFloat = 0
    spread: NonNegativeFloat = 0
    slippage: NonNegativeFloat = 0
    impact: NonNegativeFloat = 0

    def rates(self):
        common = (
            (self.brokerage + self.exchange + self.sebi) * (1 + self.gst)
            + self.spread / 2
            + self.slippage
            + self.impact
        )
        return common + self.stamp + self.buy_stt, common + self.sell_stt, self.dp


class Settings(Model):
    experiment_id: str = Field(default="baseline", pattern=r"^[a-zA-Z0-9_-]+$")
    start: date = date(2025, 1, 1)
    end: date | None = None
    seed: int = 42
    strategy: Literal[
        "dynamic_ema_ranking", "weekly_ema_base", "ema_rank_and_hold", "ema_hybrid"
    ] = "dynamic_ema_ranking"
    universe: str = "ALL"
    membership: str | None = None
    classifications: str | None = None
    distributions: str | None = None
    series: list[Literal["EQ", "BE"]] = ["EQ", "BE"]
    symbols: list[str] = []
    exclude_regex: str | None = None
    min_price: NonNegativeFloat = 20
    price_filter: Literal["latest", "point_in_time"] = "latest"
    min_turnover: NonNegativeFloat = 0
    min_coverage: float = Field(default=0, ge=0, le=1)
    lookback_months: PositiveInt = 18
    rebalance_months: PositiveInt = 12
    top_n: PositiveInt = 10
    capital: PositiveFloat = 1_000_000
    cost: float = Field(default=0.002, ge=0, lt=1)
    mode: Literal["research", "realistic"] = "research"
    charges: list[Charges] = []
    participation: float = Field(default=0.01, gt=0, le=1)
    settlement_days: int = Field(default=0, ge=0)
    idle_rate: NonNegativeFloat = 0
    rebalance: Literal["reset", "retain"] = "reset"
    rank: Literal[
        "net",
        "cagr",
        "calmar",
        "sharpe",
        "sortino",
        "profit_factor",
        "ex_best",
        "win_rate",
        "rs",
        "composite",
        "momentum",
        "wilson",
        "bayesian",
    ] = "net"
    weights: dict[str, NonNegativeFloat] = {
        "net": 0.3,
        "calmar": 0.2,
        "rs": 0.2,
        "consistency": 0.15,
        "profit_factor": 0.1,
        "liquidity": 0.05,
    }
    min_trades: int = Field(default=0, ge=0)
    min_win_rate: float = Field(default=0, ge=0, le=1)
    include_forced: bool = True
    rs_months: PositiveInt = 6
    rs_filter: Literal["positive", "top10", "top20", "rising"] | None = None
    regime: (
        Literal["bull_only", "block_bear", "bear_exit", "scaled", "neutral_half"] | None
    ) = None
    exit: Literal[
        "ema10",
        "ema21",
        "ema30",
        "ema40",
        "ema50",
        "double",
        "double_or_50",
        "profit_lock",
        "loss_guard",
        "cross",
        "atr",
        "chandelier",
        "percent",
        "partial",
        "staged",
    ] = "ema21"
    volume_exit: (
        Literal["confirm", "fast_break", "down", "profit_down", "fade", "surge"] | None
    ) = None
    exit_volume_multiple: NonNegativeFloat = 1.25
    atr_multiple: PositiveFloat = 3
    trail: float = Field(default=0.12, gt=0, lt=1)
    intraday: bool = False
    take_profit: PositiveFloat = 0.25
    hold_fraction: float = Field(default=0.5, gt=0, lt=1)
    filters: list[
        Literal[
            "volume",
            "volume10",
            "session_volume",
            "obv4",
            "weekly_vwap",
            "monthly_vwap",
            "obv",
            "ema50_up",
            "ema21_up",
            "adx",
            "di",
            "high20",
            "high52",
            "near_high",
            "separation",
            "extension",
        ]
    ] = []
    volume_multiple: NonNegativeFloat = 1
    adx_min: NonNegativeFloat = 20
    separation: NonNegativeFloat = 0.01
    extension: PositiveFloat = 0.2
    watchlist: PositiveInt | None = None
    refresh_watchlist: bool = False
    sector_limit: PositiveInt | None = None
    sector_cap: float | None = Field(default=None, gt=0, le=1)
    correlation_limit: float | None = Field(default=None, ge=-1, le=1)
    sizing: Literal["equal", "inverse_vol", "atr", "risk_parity", "fixed_risk"] = (
        "equal"
    )
    risk: float = Field(default=0.01, gt=0, le=1)
    max_weight: float = Field(default=1, gt=0, le=1)
    random_runs: int = Field(default=500, ge=0)

    @model_validator(mode="after")
    def check(self):
        if self.end and self.start > self.end:
            raise ValueError("start follows end")
        if self.universe != "ALL" and not self.membership:
            raise ValueError("Historical membership CSV required")
        if (self.sector_limit or self.sector_cap) and not self.classifications:
            raise ValueError("Historical sector CSV required")
        if self.charges and self.mode != "realistic":
            raise ValueError("Detailed charges require realistic mode")
        if self.watchlist and self.watchlist < self.top_n:
            raise ValueError("watchlist smaller than top_n")
        if (self.intraday or self.sizing == "fixed_risk") and self.exit not in (
            "percent",
            "atr",
            "chandelier",
            "partial",
        ):
            raise ValueError("A defined trailing stop is required")
        if self.volume_exit and (
            self.strategy != "dynamic_ema_ranking"
            or self.exit not in ("ema21", "profit_lock", "ema10", "cross", "double")
        ):
            raise ValueError("Volume exits require a supported dynamic EMA strategy")
        if self.volume_exit == "confirm" and self.exit not in (
            "ema21",
            "ema10",
            "profit_lock",
        ):
            raise ValueError("Confirmation requires a persistent EMA close signal")
        if self.strategy == "ema_hybrid" and self.exit != "ema21":
            raise ValueError("Hybrid uses EMA21")
        if self.strategy == "ema_rank_and_hold" and self.exit != "ema21":
            raise ValueError("Hold has no active exit")
        if self.strategy == "weekly_ema_base" and any(
            (
                self.filters,
                self.exit != "ema21",
                self.regime,
                self.sizing != "equal",
                self.watchlist,
            )
        ):
            raise ValueError(
                "Use dynamic_ema_ranking to test changes to the weekly baseline"
            )
        if self.rank == "composite" and not set(self.weights) <= {
            "net",
            "cagr",
            "calmar",
            "sharpe",
            "sortino",
            "profit_factor",
            "ex_best",
            "win_rate",
            "rs",
            "momentum",
            "wilson",
            "bayesian",
            "consistency",
            "liquidity",
        }:
            raise ValueError("Unsupported composite metric")
        if self.rank == "composite" and not sum(self.weights.values()):
            raise ValueError("Empty weights")
        return self

    def fees(self, day):
        if not self.charges:
            return self.cost, self.cost, 0.0
        valid = [x for x in self.charges if x.effective <= day.date()]
        if not valid:
            raise ValueError(f"No charges for {day}")
        return max(valid, key=lambda x: x.effective).rates()

    def variant(self, **changes):
        return Settings(**(self.model_dump() | changes))
