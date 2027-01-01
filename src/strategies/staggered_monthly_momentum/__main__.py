import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd

from .fills import decimal_units
from .runner import load_prices, membership, run
from .strategy import DEFAULT_CONTRIBUTION, DISPLAY_NAME


def main():
    parser = argparse.ArgumentParser(description=f"{DISPLAY_NAME} paper planner")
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
        help="Override MongoDB membership with a Nifty 500 CSV at signal close",
    )
    parser.add_argument(
        "--snapshot", type=Path, help="Repository market snapshot instead of MongoDB"
    )
    parser.add_argument("--state", type=Path, help="Last month's paper state.json")
    parser.add_argument("--cost-bps", type=int, default=20)
    parser.add_argument(
        "--contribution",
        default=str(DEFAULT_CONTRIBUTION // 100),
        help="Monthly contribution in INR. Use 0 to rebalance without adding funds.",
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New directory for this run"
    )
    args = parser.parse_args()
    try:
        contribution = decimal_units(args.contribution, "contribution in rupees", 100)
    except ValueError as error:
        parser.error(str(error))
    day = pd.Timestamp(args.as_of)
    execution = pd.Timestamp(args.execute_on) if args.execute_on else None
    members = membership(args.members, day)
    state = json.loads(args.state.read_text()) if args.state else None
    month = day.to_period("M")
    last = execution if execution is not None else month.end_time.normalize()
    prices = load_prices(args.snapshot, (month - 10).start_time, last)
    report, updated = run(
        prices, members, day, state, execution, args.cost_bps, contribution=contribution
    )
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in [("plan", report), ("state", updated)]:
        if data is not None:
            (args.output / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
