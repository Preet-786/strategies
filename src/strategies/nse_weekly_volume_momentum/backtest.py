"""Backtest the selected preset and write reproducible ledgers."""

import json
import math
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import pandas as pd

from utils.backtesting.analytics import calendar, metrics, performance
from utils.backtesting.engine import run
from utils.backtesting.market import Market
from utils.backtesting.membership import memberships
from utils.backtesting.ranking import schedule
from utils.backtesting.reconcile import reconcile
from utils.market_data import file_hash

from .strategy import DEFAULT_END, configuration


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False, default=str) + "\n")


def annual_results(result, cfg):
    equity = result.equity.equity
    rows = []
    start_value = cfg.capital
    for year, curve in equity.groupby(equity.index.year):
        closed = result.trades
        if len(closed):
            closed = closed[closed.exit.dt.year == year]
        wins = int((closed.pnl > 0).sum()) if len(closed) else 0
        rows.append(
            {
                "year": year,
                "start_value": start_value,
                "end_value": curve.iloc[-1],
                "return": curve.iloc[-1] / start_value - 1,
                "max_drawdown": performance(curve, start_value)["max_drawdown"],
                "closed": len(closed),
                "wins": wins,
                "win_rate": wins / len(closed) if len(closed) else None,
            }
        )
        start_value = curve.iloc[-1]
    return pd.DataFrame(rows)


def selected_baskets(m, cfg, result):
    selected = result.rankings.loc[
        result.rankings.selected, ["stockId", "symbol", "cutoff", "rank", "net"]
    ].copy()
    ends = {cutoff: m.days[i] for i, cutoff in schedule(m, cfg).items()}
    selected["reset"] = selected.cutoff.map(ends)
    selected["entries"] = 0
    if len(result.orders):
        buys = result.orders.loc[
            result.orders.side == "buy", ["date", "stockId"]
        ].copy()
        if len(buys):
            reset_dates = pd.DatetimeIndex(sorted(ends.values()))
            buys["reset"] = reset_dates[
                reset_dates.searchsorted(buys.date, side="right") - 1
            ]
            counts = buys.groupby(["reset", "stockId"]).size()
            selected["entries"] = counts.reindex(
                selected.set_index(["reset", "stockId"]).index, fill_value=0
            ).to_numpy()
    return selected


def backtest(
    snapshot: Path,
    output: Path,
    *,
    membership: Path | None = None,
    end=DEFAULT_END,
    **options,
):
    """Read a frozen snapshot and publish one new output directory on success."""
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((snapshot / "source.json").read_text())
    for name in ("prices.parquet", "actions.parquet", "indices.parquet"):
        if file_hash(snapshot / name) != manifest["hashes"][name]:
            raise ValueError(f"Snapshot checksum mismatch: {name}")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "backtest"
        stage.mkdir()
        if membership is None:
            members = memberships(snapshot, stage / "membership", end=end)
        else:
            members = stage / "membership.csv"
            copyfile(membership, members)
        cfg = configuration(members, end=end, **options)
        m = Market.load(snapshot, cfg)
        result = run(m, cfg)
        reconcile(result, cfg)
        kpis = metrics(result, cfg)
        if result.trades.empty:
            kpis.update(wins=0, losses=0, win_rate=None, average_net_pnl=None)
        else:
            kpis["average_net_pnl"] = result.trades.pnl.mean()
        kpis["open_positions"] = (
            int((result.positions.date == result.equity.index[-1]).sum())
            if len(result.positions)
            else 0
        )
        kpis["annual_returns"] = {
            str(year): value
            for year, value in calendar(result.equity.equity, cfg.capital, "Y").items()
        }
        kpis = {k: v.item() if hasattr(v, "item") else v for k, v in kpis.items()}
        kpis = {
            key: None
            if isinstance(value, float) and not math.isfinite(value)
            else value
            for key, value in kpis.items()
        }
        write_json(
            stage / "summary.json",
            {
                "settings": cfg.variant(
                    membership=str(members.relative_to(stage))
                ).model_dump(mode="json"),
                "source": manifest,
                "membership_sha256": file_hash(members),
                "first_session": str(result.equity.index[0].date()),
                "last_session": str(result.equity.index[-1].date()),
                "metrics": kpis,
            },
        )
        annual_results(result, cfg).to_csv(stage / "annual.csv", index=False)
        selected_baskets(m, cfg, result).to_csv(stage / "baskets.csv", index=False)
        result.equity.to_csv(stage / "equity.csv")
        result.trades.to_csv(stage / "trades.csv", index=False)
        result.orders.to_csv(stage / "orders.csv", index=False)
        result.positions.to_csv(stage / "positions.csv", index=False)
        stage.rename(output)
    return kpis
