import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd

from .runner import load_prices, membership, run


def main():
    parser = argparse.ArgumentParser(description="Staggered C6 monthly paper planner")
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        required=True,
        help="Last completed trading session of the signal month",
    )
    parser.add_argument(
        "--execute-on",
        type=date.fromisoformat,
        help="Simulate first next-session open and save paper state",
    )
    parser.add_argument(
        "--members",
        type=Path,
        required=True,
        help="Nifty 500 constituent CSV at signal close",
    )
    parser.add_argument(
        "--snapshot", type=Path, help="Repository market snapshot instead of MongoDB"
    )
    parser.add_argument("--state", type=Path, help="Last month's paper state.json")
    parser.add_argument("--cost-bps", type=int, default=20)
    parser.add_argument(
        "--output", type=Path, required=True, help="New directory for this run"
    )
    args = parser.parse_args()
    day = pd.Timestamp(args.as_of)
    execution = pd.Timestamp(args.execute_on) if args.execute_on else None
    members = membership(args.members, day)
    state = json.loads(args.state.read_text()) if args.state else None
    prices = load_prices(
        args.snapshot, (day.to_period("M") - 10).start_time, execution or day
    )
    report, updated = run(prices, members, day, state, execution, args.cost_bps)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in [("plan", report), ("state", updated)]:
        if data is not None:
            (args.output / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
