"""Replay daily swing setups on the local NSE snapshot and write comparison CSVs."""

import argparse
import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import pandas as pd

from strategies.nse_weekly_volume_momentum.strategy import configuration
from utils.backtesting.analytics import metrics
from utils.backtesting.engine import Book, Result, run
from utils.backtesting.market import Market
from utils.backtesting.membership import memberships
from utils.backtesting.ranking import schedule
from utils.backtesting.ranking_cache import cached_ranker
from utils.backtesting.reconcile import reconcile
from utils.market_data import file_hash

from research.swing_signals import build_signals

LATER = date(2026, 2, 1)
COSTS = (0.002, 0.005)
SELECTIONS = ("broad_cap5", "top5", "top10", "top20")


def run_daily(m, cfg, entry, exit_, selection, baskets, until):
    book = Book(m, cfg)
    boundaries = schedule(m, cfg)
    end = len(m.days) if until is None else m.days.searchsorted(until)
    labels = m.labels(m.days[min(boundaries)])
    book.labels = labels
    policy = SimpleNamespace(states=m.regime.state.to_numpy())
    pending = {}
    eligible = np.array([], dtype=int)
    for i in range(min(boundaries), end):
        signal_day = i - 1
        for j in book.pos:
            if exit_[signal_day, j]:
                pending.setdefault(j, "signal")
        if i in boundaries:
            eligible = baskets[boundaries[i]]
            pending.update((j, "reselection") for j in book.pos)

        sold = set()
        for j, reason in list(pending.items()):
            if m.traded[i, j]:
                book.sell(i, j, 0, m.open[i, j], reason)
                del pending[j]
                if reason != "reselection":
                    sold.add(j)

        equity = book.value(i, opening=True)
        if i in boundaries:
            book.budget = {
                j: max(0, equity / cfg.top_n - (book.pos[j].basis if j in book.pos else 0))
                for j in eligible
            }

        # Retry pending exits after missing bars. Entry orders expire after
        # the next exchange open, including on a stock-specific missing bar.
        candidates = eligible[
            entry[signal_day, eligible]
            & np.isin(m.series[signal_day, eligible], cfg.series)
            & (m.raw_close[signal_day, eligible] > cfg.min_price)
            & m.traded[i, eligible]
            & (m.raw_open[i, eligible] > cfg.min_price)
        ]
        if selection == "broad_cap5" and candidates.size:
            liquidity = m.turnover[signal_day, candidates]
            candidates = candidates[np.argsort(-liquidity, kind="stable")]
        for j in candidates:
            if len(book.pos) >= cfg.top_n:
                break
            if j in book.pos or j in sold:
                continue
            if selection == "broad_cap5":
                book.budget[j] = equity / cfg.top_n
            book.buy(i, j, 1.0, equity, 0.0)
        book.close_day(i, policy, labels)

    return Result(
        equity=pd.DataFrame(book.daily).set_index("date"),
        trades=pd.DataFrame(book.trades),
        positions=pd.DataFrame(book.positions),
        orders=pd.DataFrame(book.orders),
        rankings=pd.DataFrame(),
        decisions=pd.DataFrame(),
    )


def record(m, cfg, result, labels, summaries, trade_frames):
    reconcile(result, cfg)
    kpis = metrics(result, cfg)
    if not result.trades.empty:
        organic = result.trades[result.trades.reason != "reselection"]
        kpis["signal_trades"] = len(organic)
        kpis["signal_win_rate"] = organic.pnl.gt(0).mean()
    summaries.append(
        labels
        | {
            "first_session": result.equity.index[0].date(),
            "last_session": result.equity.index[-1].date(),
            "sessions": len(result.equity),
            "open_positions": (
                int(result.positions.date.eq(result.equity.index[-1]).sum())
                if not result.positions.empty
                else 0
            ),
        }
        | kpis
    )
    if not result.trades.empty:
        trade_frames.append(result.trades.assign(**labels))


def write_deltas(summary, keys, fields, column, baseline, path):
    compared = summary.loc[summary[column] != baseline, keys + [column] + fields]
    reference = summary.loc[summary[column] == baseline, keys + fields]
    paired = compared.merge(reference, on=keys, suffixes=("", "_reference"), validate="many_to_one")
    deltas = {f"{field}_delta": paired[field] - paired[f"{field}_reference"] for field in fields}
    paired[keys + [column]].assign(**deltas).to_csv(path, index=False)


def compare(snapshot, output):
    manifest = json.loads((snapshot / "source.json").read_text())
    for name in ("prices", "actions", "indices"):
        filename = f"{name}.parquet"
        if file_hash(snapshot / filename) != manifest["hashes"][filename]:
            raise ValueError(f"Snapshot checksum mismatch: {filename}")
    if output.exists():
        raise FileExistsError(output)
    summaries = []
    trade_frames = []
    basket_rows = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "results"
        stage.mkdir()
        members = memberships(snapshot, stage / "membership")
        base = configuration(members)
        m = Market.load(snapshot, base)
        signals, high_volume = build_signals(m)
        ranker = cached_ranker(m)
        for cost in COSTS:
            for period, start, until in (
                ("full", base.start, None),
                ("early", base.start, pd.Timestamp(LATER)),
                ("later", LATER, None),
            ):
                cfg = base.variant(start=start, cost=cost)
                cutoffs = {
                    cutoff
                    for i, cutoff in schedule(m, cfg).items()
                    if until is None or m.days[i] < until
                }
                rankings = {}
                for cutoff in sorted(cutoffs):
                    ranking = ranker(m, cfg, cutoff)
                    rankings[cutoff] = ranking.loc[ranking.reason == ""]
                    if period == "full":
                        basket_rows.append(
                            rankings[cutoff][["symbol", "cutoff", "rank", "net"]]
                            .head(20)
                            .reset_index()
                            .assign(cost=cost)
                        )

                tags = {"period": period, "cost_per_side": cost}
                for weekly_variant, filters, volume_exit in (
                    ("off", [], None),
                    ("entry", ["volume"], None),
                    ("exit", [], "surge"),
                    ("entry_and_exit", ["volume"], "surge"),
                ):
                    weekly = cfg.variant(filters=filters, volume_exit=volume_exit)
                    result = run(m, weekly, ranker=ranker, until=until)
                    labels = dict(strategy="weekly_baseline", selection="top5", volume=weekly_variant)
                    record(m, weekly, result, tags | labels, summaries, trade_frames)

                for selection in SELECTIONS:
                    n = 5 if selection == "broad_cap5" else int(selection.removeprefix("top"))
                    daily = cfg.variant(top_n=n, filters=[], volume_exit=None)
                    baskets = {
                        cutoff: (rows if selection == "broad_cap5" else rows.head(n)).j.to_numpy()
                        for cutoff, rows in rankings.items()
                    }
                    for strategy, (entry, exit_) in signals.items():
                        for volume, selected in (("off", entry), ("entry", entry & high_volume)):
                            result = run_daily(m, daily, selected, exit_, selection, baskets, until)
                            labels = dict(strategy=strategy, selection=selection, volume=volume)
                            record(m, daily, result, tags | labels, summaries, trade_frames)
                print(f"Completed {period}, {cost:.2%} per side", flush=True)

        summary = pd.DataFrame(summaries)
        summary.to_csv(stage / "summary.csv", index=False)
        pd.concat(trade_frames, ignore_index=True).to_csv(stage / "closed_trades.csv", index=False)
        pd.concat(basket_rows, ignore_index=True).to_csv(stage / "ranked_baskets.csv", index=False)
        keys = ["period", "cost_per_side", "strategy"]
        fields = ["trades", "win_rate", "cagr", "max_drawdown", "expectancy", "profit_factor", "exposure"]
        write_deltas(summary, keys + ["selection"], fields, "volume", "off",
                     stage / "volume_effect.csv")
        daily = summary[summary.strategy != "weekly_baseline"]
        write_deltas(daily, keys + ["volume"], fields, "selection", "broad_cap5",
                     stage / "selection_effect.csv")
        (stage / "inputs.json").write_text(
            json.dumps(
                {
                    "snapshot": snapshot.name,
                    "source": manifest,
                    "membership_sha256": file_hash(members),
                    "settings": base.variant(membership="membership/membership.csv").model_dump(mode="json"),
                    "quality": m.quality,
                },
                indent=2,
            ) + "\n"
        )
        stage.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compare(args.snapshot, args.output)
