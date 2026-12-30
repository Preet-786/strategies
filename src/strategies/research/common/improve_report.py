"""Write IMPROVEMENTS.md from the saved filter, allocation and index runs."""

import pandas as pd

from .run import ROOT

OUT = ROOT / "common/results"
NAMES = {
    "bollinger_reversion": "Bollinger",
    "double_seven": "Double seven",
    "rsi2_reversion": "RSI(2)",
    "cumulative_rsi": "Cumulative RSI",
    "down_streak": "Three down closes",
    "NIFTY_500": "Nifty 500",
    "NIFTY_MIDCAP_150": "Midcap 150",
    "NIFTY_SMALLCAP_250": "Smallcap 250",
    "NIFTY_MICROCAP_250": "Microcap 250",
    "COMBINED": "Combined 750",
    "none": "None",
    "volume+market200": "Filtered",
}
SIGNALS = {
    "signals": "Signals",
    "win_rate": "Win rate",
    "avg_return_per_trade": "Avg return/trade",
    "median_return_per_trade": "Median",
    "avg_win": "Avg win",
    "avg_loss": "Avg loss",
    "profit_factor": "Profit factor",
    "avg_sessions_held": "Sessions held",
}
PORTFOLIO = {
    "portfolio_trades": "Trades",
    "portfolio_win_rate": "Win rate",
    "portfolio_avg_return_per_trade": "Avg return/trade",
    "total_return": "Total return",
    "cagr": "CAGR",
    "max_drawdown": "Max DD",
    "sharpe": "Sharpe",
    "exposure": "Money invested",
    "final_of_10_lakh": "Rs 10 lakh became",
}
COUNT = {"signals", "portfolio_trades"}
PLAIN = {"profit_factor", "sharpe", "avg_sessions_held"}


def cell(key, x):
    if pd.isna(x):
        return "-"
    if key in COUNT:
        return f"{x:.0f}"
    if key in PLAIN:
        return f"{x:.2f}"
    if key == "final_of_10_lakh":
        return f"{x / 100000:.2f} lakh"
    return f"{x:.2%}" if "per_trade" in key else f"{x:.1%}"


def table(frame, keys, columns):
    head = [*keys.values(), *columns.values()]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for row in frame.to_dict("records"):
        values = [NAMES.get(row[k], str(row[k])) for k in keys]
        values += [cell(k, row[k]) for k in columns]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def render():
    d = pd.read_csv(OUT / "improvements.csv")
    u = pd.read_csv(OUT / "universes.csv")
    base = d[(d.exit == "original") & d["filter"].isin(["none", "volume+market200"])]
    whole = base[base.period == "2024-26"]
    dev = (
        d[d.period.isin(["2024", "2025"])]
        .groupby(["filter", "exit"], sort=False)[
            ["win_rate", "avg_return_per_trade", "total_return", "max_drawdown"]
        ]
        .mean()
        .reset_index()
    )
    full = u[u.period == "2024-26"]
    keys = {"strategy": "Strategy", "filter": "Filter"}
    by_index = {"universe": "Index", **keys}
    periods = {**keys, "period": "Period"}
    nifty = pd.read_csv(OUT / "nifty500.csv")
    nifty_rows = "\n".join(
        f"| {r.period} | {r.total_return:.1%} | {r.max_drawdown:.1%} |" for r in nifty.itertuples()
    )
    text = f"""# Improving the reversion setups

"Filtered" means signal-day volume above 1.5x its 20-day average, and Nifty 500 above its 200-day average.
Both are read at the close before the buy. Cost is 0.2% per side. Demerger-affected trades are left out.

**Signals** are every trade the rule produced. **Portfolio** is what 10 equal slots could actually buy, most liquid first. Idle money earns nothing unless stated.

## Verdict

- The filter raises the average return per signal in 2024-25, mostly in 2024. It does not hold in 2026, and changes little in 2022-23.
- At portfolio level no setup on the combined 750 made money over 2024-26.
- Midcap 150 is the one index where all five filtered setups made money, about 2% to 5% a year. NIFTY 500 returned more.
- A 10% stop and a 10-session limit made results worse. No buy order or slot count that did well in 2024-25 made money in 2026.

## Each index, 2024-26: signals

{table(full, by_index, SIGNALS)}

## Each index, 2024-26: portfolio

{table(full, by_index, PORTFOLIO | {"cagr_with_6pct_on_idle_cash": "CAGR if idle cash earns 6%"})}

The 6% rate is an assumption, not market data.

## Each index by year: total portfolio return

{table(u[u.period != "2024-26"].pivot_table(index=["universe", "strategy", "filter"], columns="period", values="total_return").reset_index(), by_index, {"2024": "2024", "2025": "2025", "2026": "2026"})}

## Combined 750 by period: signals

2022-23 (from July 2022) was not used to choose anything. Index history starts in 2024, so that period uses the 750 most traded stocks at the time.

{table(base, periods, SIGNALS)}

## Combined 750 by period: portfolio

{table(base, periods, PORTFOLIO)}

## How the filter was chosen

Averages across the five setups for 2024 and 2025 only.

{table(dev, {"filter": "Filter", "exit": "Exit"}, {"win_rate": "Win rate", "avg_return_per_trade": "Avg return/trade", "total_return": "Portfolio return per year", "max_drawdown": "Max DD"})}

## NIFTY 500 for comparison

| Period | Total return | Max DD |
|---|---|---|
{nifty_rows}

## Limits

- Portfolio results depend heavily on which signals get bought. Changing only the history before 2024 moves some 2024-26 totals by a few points.
- Many variants were tried on the same data.

## Run

```bash
.env/bin/python -m strategies.research.common.improve
.env/bin/python -m strategies.research.common.allocation
.env/bin/python -m strategies.research.common.universes
.env/bin/python -m strategies.research.common.improve_report
```
"""
    (ROOT / "IMPROVEMENTS.md").write_text(text)
    print(whole.shape)


if __name__ == "__main__":
    render()
