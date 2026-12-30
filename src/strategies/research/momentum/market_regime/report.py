"""Write the market regime README from the saved runs."""

from pathlib import Path

import pandas as pd

from ...common.improve_report import NAMES, PORTFOLIO, SIGNALS, table

HERE = Path(__file__).parent


def render():
    d = pd.read_csv(HERE / "results/momentum.csv", keep_default_na=False, na_values={"avg_loss": [""], "avg_win": [""]})
    s = pd.read_csv(HERE / "results/swing.csv")
    states = pd.read_csv(HERE / "results/states.csv")
    keys = ["index", "definition", "action"]
    columns = {
        "trades": "Trades", "win_rate": "Win rate", "avg_return_per_trade": "Avg return/trade",
        "avg_win": "Avg win", "avg_loss": "Avg loss", "holding_days": "Days held",
        "total_return": "Total return", "cagr": "CAGR", "max_drawdown": "Max DD",
        "sharpe": "Sharpe", "exposure": "Money invested", "final_of_10_lakh": "Rs 10 lakh became",
    }
    base = d[d["index"] == "None"].set_index("start")
    rows = []
    for key, g in d.groupby(keys, sort=False):
        g = g.set_index("start")
        row = dict(zip(keys, key)) | g[list(columns)].median().to_dict()
        row["cagr_better"] = f"{(g.cagr > base.cagr + 1e-9).sum()} of {len(g)}"
        row["dd_lower"] = f"{(g.max_drawdown < base.max_drawdown - 1e-9).sum()} of {len(g)}"
        rows.append(row)
    head = ["Regime index", "Definition", "Action", *columns.values(), "Starts with higher CAGR", "Starts with lower DD"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        cells = []
        for k in columns:
            x = r[k]
            if k == "trades" or k == "holding_days":
                cells.append(f"{x:.1f}")
            elif k == "sharpe":
                cells.append(f"{x:.2f}")
            elif k == "final_of_10_lakh":
                cells.append(f"{x / 100000:.2f} lakh")
            elif "per_trade" in k:
                cells.append(f"{x:.2%}")
            else:
                cells.append(f"{x:.1%}")
        lines.append("| " + " | ".join([*(r[k] for k in keys), *cells, r["cagr_better"], r["dd_lower"]]) + " |")
    momentum = "\n".join(lines)
    swing = s[s.period == "2024-26"]
    swing_keys = {"index": "Index", "strategy": "Strategy", "filter": "Filter"}
    yearly = (
        s.groupby(["index", "filter", "period"], sort=False).total_return.mean().unstack().reset_index()
    )
    state_rows = "\n".join(
        f"| {r.index_} | {r.definition} | {r.bull:.0%} | {r.neutral:.0%} | {r.bear:.0%} | {r.switches} |"
        for r in states.rename(columns={"index": "index_"}).itertuples()
    )
    text = f"""# Market regime from index data

January 2024 to 24 December 2026. A regime is read from an index's completed week and acts from the next week's open.

- **30-week trend:** bull when the close is above a rising 30-week average, bear when below a falling one, otherwise neutral.
- **Above SMA200 / SMA50:** bull when the daily close at week end is above that average, otherwise bear.

## Verdict

- **Weekly momentum strategy:** no regime setting raised the median CAGR by more than 0.2 points. Most lowered it. Several lowered drawdown, mainly by holding more cash.
- **Swing setups:** a regime filter from each index's own data reduced losses on average, but they stayed negative. It did not help in 2024, and it hurt Midcap 150.
- Regime switches are few over three years, so these results rest on a handful of market episodes.

## Weekly momentum strategy

Medians over 12 start months, February 2024 to January 2025. The last two columns compare each start with the same start without a filter.

{momentum}

## Swing setups, filtered by their own index

### Portfolio total return by year, average of the five setups

{table(yearly, {"index": "Index", "filter": "Filter"}, {"2024": "2024", "2025": "2025", "2026": "2026", "2024-26": "2024-26"})}

### Signals, 2024-26

{table(swing, swing_keys, SIGNALS)}

### Portfolio of 10 slots, 2024-26

{table(swing, swing_keys, PORTFOLIO)}

## How often each state was on

| Index | Definition | Bull | Neutral | Bear | Switches |
|---|---|---|---|---|---|
{state_rows}

## Run

```bash
.env/bin/python -m strategies.research.momentum.market_regime.momentum
.env/bin/python -m strategies.research.momentum.market_regime.swing
.env/bin/python -m strategies.research.momentum.market_regime.report
```
"""
    (HERE / "README.md").write_text(text)


if __name__ == "__main__":
    render()
