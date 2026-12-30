"""Small deterministic fixtures exercise timing and accounting, never reported as performance."""

import numpy as np
import pandas as pd
import pytest

from utils.backtesting.analytics import performance
from utils.backtesting.config import Settings
from utils.backtesting.engine import run
from utils.backtesting.market import Market, completed
from utils.backtesting.ranking import ranking


@pytest.fixture
def cfg():
    return Settings(start="2024-04-01", lookback_months=3, top_n=1, random_runs=3)


def prices():
    dates = pd.bdate_range("2022-01-03", "2024-05-31")
    frames = []
    for stock, rate in [("A", 0.12), ("B", 0.025)]:
        c = 10 + rate * np.arange(len(dates))
        frames.append(
            pd.DataFrame(
                {
                    "stockId": stock,
                    "symbol": stock,
                    "date": dates,
                    "series": "EQ",
                    "open": c - 0.01,
                    "high": c + 1,
                    "low": c - 1,
                    "close": c,
                    "volume": 200,
                    "turnover": c * 200,
                    "adjFactor": 1.0,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def market(cfg, df=None):
    return Market(
        prices() if df is None else df,
        pd.DataFrame(columns=["exDate", "actionType"]),
        pd.DataFrame(index=pd.DatetimeIndex([])),
        cfg,
    )


def test_weekly_ema_holiday_special_session_and_warmup(cfg):
    d = prices()
    d = d[d.date != "2023-01-06"].copy()
    extra = d[(d.date == "2023-01-05") & (d.stockId == "A")].copy()
    extra["date"] = pd.Timestamp("2023-01-07")
    extra["close"] += 0.5
    m = market(cfg, pd.concat([d, extra]))
    w = m.w
    assert w["close"].loc["2023-01-08", "A"] == extra.close.iloc[0]
    assert w["volume"].loc["2023-01-08", "A"] == 1000
    assert w["volume"].loc["2023-01-08", "B"] == 800
    assert not w["entry"].iloc[:49].any().any()
    assert w["entry"].iloc[49].all()
    pd.testing.assert_frame_equal(
        w["ema21"], w["close"].ewm(span=21, adjust=False).mean()
    )
    assert completed(pd.Timestamp("2023-01-06")) == pd.Timestamp("2023-01-01")


def test_price_filter_only_latest_raw_strictly_above(cfg):
    d = prices()
    d.loc[d.stockId == "A", "adjFactor"] = 0.1
    mask = (d.stockId == "B") & (d.date == d.date.max())
    d.loc[mask, ["open", "high", "low", "close"]] = 20
    m = market(cfg, d)
    f = ranking(m, cfg, pd.Timestamp("2024-03-31"))
    assert f.at["A", "reason"] == ""
    assert f.at["B", "reason"] == "price floor"
    assert m.close[-1, 0] < 20
    assert f.at["A", "net"] > 0


def test_future_data_cannot_change_past_in_historical_mode(cfg):
    cfg = cfg.variant(price_filter="point_in_time")
    d = prices()
    m = market(cfg, d.copy())
    cutoff = pd.Timestamp("2024-03-31")
    d.loc[d.date > cutoff, ["open", "high", "low", "close"]] *= 0.001
    other = market(cfg, d)
    pd.testing.assert_frame_equal(
        m.w["entry"].loc[:cutoff], other.w["entry"].loc[:cutoff]
    )
    pd.testing.assert_frame_equal(ranking(m, cfg, cutoff), ranking(other, cfg, cutoff))


def test_membership_uses_snapshot_before_decision(cfg, tmp_path):
    file = tmp_path / "members.csv"
    file.write_text(
        "date,stockId,universe\n2024-01-01,B,NIFTY 500\n2024-04-01,A,NIFTY 500\n"
    )
    cfg = cfg.variant(universe="NIFTY 500", membership=str(file))
    m = market(cfg)
    assert run(m, cfg).orders.symbol.iloc[0] == "B"


def test_ranking_liquidation_cost_and_forced_trade(cfg):
    m = market(cfg)
    cutoff = pd.Timestamp("2024-03-31")
    f = ranking(m, cfg, cutoff)
    i = m.days.get_loc(f.at["A", "rank_start"])
    j = m.days.searchsorted(cutoff) - 1
    expected = m.close[j, 0] * (1 - cfg.cost) / (m.open[i, 0] * (1 + cfg.cost)) - 1
    assert f.at["A", "net"] == pytest.approx(expected)
    assert f.at["A", "forced"] == 1 and f.at["A", "organic"] == 0
    organic = ranking(m, cfg.variant(include_forced=False), cutoff)
    assert organic.at["A", "trades"] == 0
    assert organic.at["A", "net"] == pytest.approx(expected)


def test_next_week_execution_and_reentry(cfg):
    d = prices()
    d.loc[(d.stockId == "A") & (d.date == "2024-04-05"), ["open", "low", "close"]] = 35
    m = market(cfg, d)
    res = run(m, cfg)
    assert res.orders.side.tolist()[:3] == ["buy", "sell", "buy"]
    assert res.orders.date.tolist()[:3] == list(
        pd.to_datetime(["2024-04-01", "2024-04-08", "2024-04-15"])
    )
    assert (res.orders.date > res.orders.signal_week).all()
    assert res.equity.available.min() > -1e-7
    assert res.positions.groupby("date").size().max() == 1


def test_rebalance_fees_and_settlement(cfg):
    cfg = cfg.variant(rebalance_months=1)
    m = market(cfg)
    a = run(m, cfg)
    b = run(m, cfg.variant(rebalance="retain"))
    assert len(a.orders) == 3 and len(b.orders) == 1
    assert a.equity.equity.iloc[-1] < b.equity.equity.iloc[-1]
    delayed = run(m, cfg.variant(settlement_days=1))
    assert delayed.orders.side.iloc[2] == "unfilled"
    assert delayed.equity.available.min() > -1e-7


def test_integer_shares_adjusted_units_and_cash(cfg):
    d = prices()
    d.loc[d.stockId == "A", "adjFactor"] = 0.25
    m = market(cfg, d)
    cfg = cfg.variant(capital=1000, mode="realistic", participation=1)
    r = run(m, cfg)
    assert (r.orders.quantity.iloc[0] * 0.25).is_integer()
    assert r.equity.available.min() >= 0
    assert r.equity.equity.iloc[-1] == pytest.approx(
        r.positions.value.iloc[-1] + r.equity.cash.iloc[-1]
    )


def test_gap_stop_does_not_use_same_day_high(cfg):
    d = prices()
    d.loc[(d.stockId == "A") & (d.date == "2024-04-01"), "high"] = 150
    cfg = cfg.variant(exit="percent", intraday=True)
    m = market(cfg, d)
    r = run(m, cfg)
    assert r.orders.date.iloc[1] == pd.Timestamp("2024-04-02")
    assert r.orders.price.iloc[1] == m.open[m.days.get_loc("2024-04-02"), 0]


def test_no_short_warmup_and_no_unknown_index(cfg):
    with pytest.raises(ValueError, match="50 completed"):
        run(market(cfg), cfg.variant(lookback_months=36))
    with pytest.raises(ValueError):
        cfg.variant(universe="NIFTY 500")
    with pytest.raises(ValueError):
        cfg.variant(sizing="fixed_risk")


def test_equity_cagr(cfg):
    m = market(cfg)
    cfg = cfg.variant(top_n=2)
    r = run(m, cfg)
    perf = performance(r.equity.equity, cfg.capital)
    assert perf["total_return"] == pytest.approx(
        r.equity.equity.iloc[-1] / cfg.capital - 1
    )


def test_dated_charges_replace_flat_cost(cfg):
    cfg = cfg.variant(
        mode="realistic",
        cost=0.1,
        charges=[
            {"effective": "2020-01-01", "brokerage": 0.001, "gst": 0.18, "dp": 10},
            {"effective": "2024-04-01", "buy_stt": 0.002},
        ],
    )
    assert cfg.fees(pd.Timestamp("2024-03-31")) == pytest.approx((0.00118, 0.00118, 10))
    assert cfg.fees(pd.Timestamp("2024-04-01")) == (0.002, 0, 0)


def test_clean_data_quality_and_vwap(cfg):
    d = prices()
    d.loc[10, "volume"] = 0
    d.loc[22, "high"] = 0
    d.loc[29, "low"] = 100
    m = market(cfg, pd.concat([d, d.iloc[[0]]]))
    assert m.quality["duplicate_rows"] == 2
    assert m.quality["invalid_prices"] == 1
    assert m.quality["invalid_ohlc"] == 2
    assert m.quality["zero_volume"] == 1
    assert m.w["weekly_vwap"].iloc[-1, 0] == pytest.approx(m.close[-5:, 0].mean())


@pytest.mark.parametrize(
    "variant",
    [
        {"strategy": "ema_rank_and_hold"},
        {"strategy": "ema_hybrid"},
        {"idle_rate": 0.04, "settlement_days": 1},
        {"mode": "realistic", "participation": 0.001},
        {"exit": "partial", "take_profit": 0.002},
        {"exit": "atr", "sizing": "fixed_risk"},
        {"watchlist": 2, "refresh_watchlist": True},
    ],
)
def test_audit_closed_and_open_books(cfg, variant):
    from utils.backtesting.reconcile import reconcile

    cfg = cfg.variant(rebalance_months=1, **variant)
    m = market(cfg)
    result = run(m, cfg)
    reconcile(result, cfg)
    result.equity.iloc[-1, 0] += 1
    with pytest.raises(ArithmeticError):
        reconcile(result, cfg)


def test_dividend_only_paid_to_overnight_holder(cfg, tmp_path):
    from utils.backtesting.reconcile import reconcile

    path = tmp_path / "cash.csv"
    path.write_text(
        "date,stockId,cash_per_share,terminal\n2024-04-01,A,2,0\n2024-04-09,A,1,0\n"
    )
    cfg = cfg.variant(distributions=str(path))
    result = run(market(cfg), cfg)
    reconcile(result, cfg)
    assert result.orders.side.tolist() == ["buy", "income"]
    assert result.equity.cash.iloc[-1] == pytest.approx(result.orders.quantity.iloc[0])


def test_missing_exit_waits_for_real_bar(cfg):
    d = prices()
    d.loc[(d.stockId == "A") & (d.date == "2024-04-05"), ["open", "low", "close"]] = 35
    d = d[~((d.stockId == "A") & (d.date == "2024-04-08"))].copy()
    r = run(market(cfg, d), cfg)
    assert r.orders.side.tolist()[:3] == ["buy", "unfilled", "sell"]
    assert r.orders.date.iloc[2] == pd.Timestamp("2024-04-09")


def test_future_data_preserves_executed_history(cfg):
    cfg = cfg.variant(price_filter="point_in_time")
    d = prices()
    a = run(market(cfg, d.copy()), cfg)
    d.loc[d.date > "2024-04-25", ["open", "low", "close", "high"]] *= 0.1
    b = run(market(cfg, d), cfg)
    pd.testing.assert_frame_equal(
        a.equity.loc[:"2024-04-25"], b.equity.loc[:"2024-04-25"]
    )
    pd.testing.assert_frame_equal(a.orders, b.orders.loc[b.orders.date <= "2024-04-25"])


def test_partial_period_cannot_generate_entry(cfg):
    m = market(cfg)
    a = run(m, cfg)
    d = prices()
    d.loc[d.date >= "2024-05-27", ["open", "high", "low", "close"]] *= 0.5
    b = run(market(cfg, d), cfg)
    pd.testing.assert_frame_equal(a.orders, b.orders)


def test_risk_parity_weights(cfg):
    from utils.backtesting.rules import weights

    m = market(cfg)
    w = weights(m, cfg.variant(top_n=2, sizing="risk_parity"), 100, [0, 1])
    assert sum(w.values()) == pytest.approx(1)
    assert all(0 < x < 1 for x in w.values())


def test_study_exclusive_window(cfg):
    result = run(market(cfg), cfg, until=pd.Timestamp("2024-04-10"))
    assert result.equity.index[-1] == pd.Timestamp("2024-04-09")
    assert result.rankings.cutoff.max() < result.equity.index[0]
    with pytest.raises(ValueError):
        run(market(cfg), cfg, until=pd.Timestamp(cfg.start))


@pytest.mark.parametrize("case", ["double_or_50", "profit_lock", "loss_guard"])
def test_exit_overlays_confirm_before_execution(cfg, case):
    d = prices()
    when = (d.date == "2024-04-05") & (d.stockId == "A")
    if case == "double_or_50":
        # One sharp drop crosses the slow average before a second confirmation.
        d.loc[when, ["open", "low", "close"]] = 35
        control = cfg.variant(exit="double")
    elif case == "profit_lock":
        d.loc[when, ["open", "low", "close"]] = 76.5
        d.loc[when, "high"] = 150
        control = cfg
    else:
        # An opening gap raises the entry price, despite an intact EMA alignment.
        d.loc[(d.date == "2024-04-01") & (d.stockId == "A"), ["open", "high"]] = 110
        control = cfg
    m = market(cfg, d)
    reference = run(m, control)
    r = run(m, cfg.variant(exit=case, trail=0.10))
    assert r.orders.iloc[1].side == "sell"
    assert r.orders.iloc[1].date == pd.Timestamp("2024-04-08")
    assert len(reference.orders[reference.orders.date <= "2024-04-08"]) == 1


def test_index_only_special_session_keeps_last_stock_quote(cfg):
    bars = prices()
    idx = pd.DataFrame({"NIFTY 500": [12000.0]}, index=pd.to_datetime(["2024-03-31"]))
    m = Market(bars, pd.DataFrame(columns=["exDate", "actionType"]), idx, cfg)
    f = ranking(
        m, cfg.variant(price_filter="point_in_time"), pd.Timestamp("2024-03-31")
    )
    assert f.at["A", "price_date"] == pd.Timestamp("2024-03-29")
    assert f.at["A", "reason"] == ""
    assert not m.traded[m.days.get_loc("2024-03-31")].any()


def test_regime_gates_use_completed_weeks_and_leave_ranking_unchanged(cfg):
    m = market(cfg)
    m.regime["state"] = "bear"
    m.regime.loc[pd.Timestamp("2024-04-07"), "state"] = "neutral"
    m.regime.loc[pd.Timestamp("2024-04-14"), "state"] = "bull"
    bull = run(m, cfg.variant(regime="bull_only"))
    blocked = run(m, cfg.variant(regime="block_bear"))
    sold = run(m, cfg.variant(regime="bear_exit"))
    assert bull.orders.iloc[0].date == pd.Timestamp("2024-04-15")
    assert blocked.orders.iloc[0].date == pd.Timestamp("2024-04-08")
    assert bull.trades.empty and blocked.trades.empty
    assert sold.trades.iloc[0].exit == pd.Timestamp("2024-04-22")
    pd.testing.assert_frame_equal(bull.rankings, blocked.rankings)


def test_regime_paired_test_swaps_whole_cycles():
    from utils.backtesting.analytics import paired_test

    a = [[0, 2]] * 4
    b = [[2, 2]] * 4
    assert paired_test(a, b) == pytest.approx(2 / 16)
    assert paired_test(b, a) == paired_test(a, b)
    assert paired_test(a, a) == 1
    assert np.isnan(paired_test(a, [[0, 0]] * 4))


def test_volume_confirmation_uses_prior_weeks_only(cfg):
    from utils.backtesting.indicators import signals

    d = prices()
    d.loc[
        (d.symbol == "A") & (d.date >= "2024-03-25") & (d.date <= "2024-03-29"),
        "volume",
    ] = 300
    m = market(cfg, d)
    k = m.weeks.get_loc(pd.Timestamp("2024-03-31"))
    assert m.w["rvol"].iat[k, 0] == pytest.approx(1.5)
    for avg in ("vol10", "vol20"):
        assert m.w[avg].iat[k, 0] == 1000
    for name in ("volume", "volume10"):
        entry, exit_ = signals(m, cfg.variant(filters=[name], volume_multiple=1.25))
        assert entry[k, 0] and not entry[k, 1]
        assert np.array_equal(exit_, m.w["exit"].to_numpy())
        assert not signals(m, cfg.variant(filters=[name], volume_multiple=1.5))[0][k, 0]
    r = run(m, cfg.variant(filters=["volume"], volume_multiple=1.25))
    assert r.orders.iloc[0].date == pd.Timestamp("2024-04-01")
    assert len(r.trades) == 0


def test_obv_separates_price_direction_from_multiperiod_volume(cfg):
    from utils.backtesting.indicators import signals

    d = prices()
    mask = (d.symbol == "A") & (d.date >= "2024-03-25") & (d.date <= "2024-03-29")
    d.loc[mask, ["open", "high", "low", "close"]] -= 1
    m = market(cfg, d)
    k = m.weeks.get_loc(pd.Timestamp("2024-03-31"))
    assert m.w["entry"].iat[k, 0]
    assert not signals(m, cfg.variant(filters=["obv"]))[0][k, 0]
    assert signals(m, cfg.variant(filters=["obv4"]))[0][k, 0]
    d.loc[mask, "volume"] = 1200
    m = market(cfg, d)
    assert not signals(m, cfg.variant(filters=["obv4"]))[0][k, 0]


def test_holiday_week_session_volume(cfg):
    d = prices()
    d = d[d.date != "2024-03-29"].copy()
    mask = (d.symbol == "A") & (d.date >= "2024-03-25") & (d.date <= "2024-03-28")
    d.loc[mask, "volume"] = 320
    m = market(cfg, d)
    k = m.weeks.get_loc(pd.Timestamp("2024-03-31"))
    assert m.w["rvol"].iat[k, 0] == pytest.approx(1.28)
    assert m.w["session_rvol"].iat[k, 0] == pytest.approx(1.60)
    assert run(m, cfg.variant(filters=["volume"], volume_multiple=1.5)).orders.empty
    result = run(m, cfg.variant(filters=["session_volume"], volume_multiple=1.5))
    assert result.orders.iloc[0].date == pd.Timestamp("2024-04-01")


def test_volume_exit_confirmation_and_fallback(cfg):
    m = market(cfg)
    k = m.weeks.get_loc(pd.Timestamp("2024-04-07"))
    m.w["ema21"].iloc[k : k + 2, 0] = 110
    c = cfg.variant(volume_exit="confirm", exit_volume_multiple=1.25)
    assert run(m, c).trades.exit.iloc[0] == pd.Timestamp("2024-04-15")
    m.w["rvol"].iat[k, 0] = 1.26
    assert run(m, c).trades.exit.iloc[0] == pd.Timestamp("2024-04-08")
    m.w["rvol"].iat[k, 0] = 1.25
    m.w["ema21"].iat[k + 1, 0] = 1
    assert run(m, c).trades.empty
    m.w["ema50"].iat[k, 0] = 1000
    assert run(m, c).trades.exit.iloc[0] == pd.Timestamp("2024-04-08")


def test_volume_surge_requires_completed_profitable_up_week(cfg):
    c = cfg.variant(volume_exit="surge", exit_volume_multiple=2)
    m = market(c)
    k = m.weeks.get_loc(pd.Timestamp("2024-04-07"))
    m.w["rvol"].iat[k, 0] = 2
    assert run(m, c).trades.empty
    m.w["rvol"].iat[k, 0] = 2.1
    t = run(m, c).trades.iloc[0]
    assert t.exit == pd.Timestamp("2024-04-08") and t.reason == "volume"
    m.w["close"].iat[k, 0] = m.w["close"].iat[k - 1, 0]
    assert run(m, c).trades.empty


def test_volume_exit_rejects_transient_cross_confirmation(cfg):
    with pytest.raises(ValueError, match="persistent"):
        cfg.variant(exit="cross", volume_exit="confirm")
