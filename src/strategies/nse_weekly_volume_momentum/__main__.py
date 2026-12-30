"""Command-line entry point for the Combined 750 backtest."""

import argparse
from datetime import date
from pathlib import Path

from utils.market_data import snapshot

from .backtest import backtest
from .strategy import DEFAULT_END, DEFAULT_START


def main():
    parser = argparse.ArgumentParser(
        description="Backtest the NSE Weekly Volume Momentum strategy"
    )
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START)
    parser.add_argument("--end", type=date.fromisoformat, default=DEFAULT_END)
    parser.add_argument(
        "--output", type=Path, required=True, help="New directory for results"
    )
    parser.add_argument(
        "--snapshot",
        type=Path,
        help="Use a saved snapshot without connecting to MongoDB",
    )
    parser.add_argument(
        "--refresh", action="store_true", help="Refresh the MongoDB snapshot"
    )
    parser.add_argument(
        "--membership",
        type=Path,
        help="Optional effective-dated membership CSV in stock ID format",
    )
    parser.add_argument(
        "--price-filter", choices=("point_in_time", "latest"), default="point_in_time"
    )
    parser.add_argument("--capital", type=float, default=1_000_000)
    parser.add_argument(
        "--cost",
        type=float,
        default=0.002,
        help="Proportional transaction cost per side",
    )
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start must be on or before --end")
    if args.snapshot and args.refresh:
        parser.error("--refresh applies only to MongoDB snapshots")
    if args.end > DEFAULT_END and not args.membership:
        parser.error(
            "Dates after the pinned archive require an updated --membership CSV"
        )
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    folder = (
        args.snapshot if args.snapshot else snapshot(args.end, refresh=args.refresh)
    )
    stats = backtest(
        folder,
        args.output,
        membership=args.membership,
        start=args.start,
        end=args.end,
        price_filter=args.price_filter,
        capital=args.capital,
        cost=args.cost,
    )
    rate = f"{stats['win_rate']:.2%}" if stats["win_rate"] is not None else "—"
    print(
        f"CAGR {stats['cagr']:.2%} | Max drawdown {stats['max_drawdown']:.2%} | "
        f"Wins {stats['wins']}/{stats['trades']} ({rate})"
    )
    print(args.output.resolve())


if __name__ == "__main__":
    main()
