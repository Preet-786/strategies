"""Write README.md and one n x m report per signal source from the study's CSVs."""

from pathlib import Path

import pandas as pd

from .study import ALL_SETUPS, ANY_PATTERN, NS, OUT, RANKS, YEARS

HERE = Path(__file__).parent
NIFTY500 = {2023: 0.258, 2024: 0.152, 2025: 0.067, 2026: -0.009}
LABEL = {"win_rate": "win rate", "avg_return": "average return per trade"}
SHOWN = [
    ("any candlestick pattern", "win_rate", 12, 5),
    ("double_seven", "win_rate", 4, 10),
    ("rsi2_reversion", "avg_return", 3, 5),
]


def table(rows, header):
    lines = ["| " + " | ".join(map(str, header)) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def pct(x, digits=0):
    return "-" if pd.isna(x) else f"{100 * x:.{digits}f}%"


def cell(r):
    return f"{pct(r['return'])} · {pct(r.signal_win_rate)} · {pct(r.signal_avg_return, 1)}"


def grids(g, level="##"):
    g = g.set_index(["ranked_by", "year", "m", "n"]).sort_index()
    out = []
    for by in RANKS:
        out.append(f"{level} Ranked by {LABEL[by]}\n")
        for year in YEARS:
            rows = [[m, *(cell(g.loc[(by, year, m, n)]) for n in NS)] for m in range(1, 13)]
            out.append(f"{level}# {year} (Nifty 500: {pct(NIFTY500[year])})\n")
            out.append(table(rows, ["m \\ n", *NS]))
    return "\n".join(out)


def main():
    g = pd.read_csv(OUT / "grid.csv")
    base = pd.read_csv(OUT / "no_selection.csv")
    key = ["source", "n", "year"]
    x = g.merge(base[[*key, "return", "signal_win_rate", "signal_avg_return"]], on=key, suffixes=("", "_all"))
    legend = "Each cell: **portfolio return · win rate · average return per trade** (after costs).\n"
    reports = HERE / "reports"
    reports.mkdir(exist_ok=True)
    for source, part in g.groupby("source", sort=False):
        name = source.replace(" ", "_").replace("+", "_")
        (reports / f"{name}.md").write_text(f"# Monthly top n: {source}\n\n{legend}\n{grids(part)}")

    means = x.groupby("year")[
        ["signal_win_rate", "signal_win_rate_all", "signal_avg_return", "signal_avg_return_all", "return", "return_all"]
    ].mean()
    selection = [
        [y, pct(r.signal_win_rate, 1), pct(r.signal_win_rate_all, 1), pct(r.signal_avg_return, 2),
         pct(r.signal_avg_return_all, 2), pct(r["return"], 1), pct(r.return_all, 1), pct(NIFTY500[y], 1)]
        for y, r in means.iterrows()
    ]
    wide = g.pivot_table(index=["source", "ranked_by", "m", "n"], columns="year", values="return")
    carry = []
    for year in YEARS[:-1]:
        best = wide[year].nlargest(20).index
        carry.append([year, pct(wide.loc[best, year].mean()), year + 1,
                      pct(wide.loc[best, year + 1].mean(), 1), pct(wide[year + 1].mean(), 1)])
    examples = []
    for source, by, m, n in SHOWN:
        q = g[(g.source == source) & (g.ranked_by == by) & (g.m == m) & (g.n == n)]
        for r in q.itertuples():
            examples.append(
                [f"{source}, {LABEL[by]}, m={m}, n={n}", r.year, r.portfolio_trades,
                 pct(r.portfolio_win_rate), pct(r.portfolio_avg_return, 1),
                 f"{r.avg_hold_sessions:.1f}", pct(q.set_index("year").loc[r.year, "return"], 1),
                 pct(r.max_drawdown, 1)]
            )
    positive = (wide > 0).all(axis=1).sum()

    text = f"""# Monthly top-n stock selection

On the first session of each month, rank stocks on the trades of a signal that **closed in the
previous m months**, keep the top n, and trade only their signals during that month.

- n = {", ".join(map(str, NS))}; m = 1 to 12; ranked by win rate or by average return per trade.
- A stock needs at least 2 closed trades and a positive average return to be picked.
- Sources: the 8 swing and momentum setups, 13 candlestick patterns (10-session hold), and both pooled.
- n equal slots, next-open fills, 0.2% cost per side, price above 20, demergers excluded.
- Each year starts fresh in cash. Universe: 750 stocks (most traded before 2024, index membership after).
- {len(wide):,} settings in total.

## Does selecting help? (average over all settings)

{table(selection, ["Year", "Win rate, selected", "Win rate, all stocks", "Per trade, selected",
                   "Per trade, all stocks", "Return, selected", "Return, all stocks", "Nifty 500"])}
Per trade, selection helped in 2023, 2024 and 2026 and hurt in 2025. Selected books often hold
less, so part of the smaller loss in 2025 and 2026 is simply more cash.

## Do the best settings stay best?

{table(carry, ["Best 20 settings of", "Their return", "Next year", "Their return then", "All settings then"])}
{positive} of {len(wide):,} settings made money in all four years.

## Three settings that were positive every year

These were found by looking at all four years, so they are **not** what you should expect next year.

{table(examples, ["Setting", "Year", "Trades", "Win rate", "Per trade", "Sessions held", "Return", "Max drawdown"])}
## Full results

- [reports/](reports/): n x m tables for every source and year.
- [results/grid.csv](results/grid.csv): every setting with all figures.
- [results/no_selection.csv](results/no_selection.csv): the same sources on all stocks.
- [results/picks_current_month.csv](results/picks_current_month.csv): December 2026 picks, pooled sources.

## Limits

- The setups need 200 sessions of history, so their signals start in mid-2022. In 2023, large m
  looks back over less than m months early in the year. There is no 2022 test.
- Delisted stocks may be missing, and prices exclude dividends.
- Annual trade counts, win rates and average trade returns group trades by entry year and include exits in later years. Annual portfolio returns and drawdowns use marks through year end.
- 2026 runs to 24 December.

## Run

    PYTHONPATH=src .env/bin/python -m strategies.research.swing.monthly_top_n.study
    PYTHONPATH=src .env/bin/python -m strategies.research.swing.monthly_top_n.report

## Pooled: {ANY_PATTERN}

{legend}
{grids(g[g.source == ANY_PATTERN], "###")}
## Pooled: {ALL_SETUPS}

{legend}
{grids(g[g.source == ALL_SETUPS], "###")}"""
    (HERE / "README.md").write_text(text)


if __name__ == "__main__":
    main()
