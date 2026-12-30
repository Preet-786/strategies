"""Write the candlestick README from the saved runs."""

from pathlib import Path

import pandas as pd

from ...common.improve_report import PORTFOLIO, SIGNALS, table

HERE = Path(__file__).parent


def markdown(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def render():
    d = pd.read_csv(HERE / "results/patterns.csv")
    top = pd.read_csv(HERE / "results/top_n.csv")
    now = pd.read_csv(HERE / "results/forming_with_record.csv")
    base = d[(d.period == "2024-26") & (d.trend == "any")].sort_values(["pattern", "volume"])
    keys = {"pattern": "Pattern", "volume": "Volume"}
    held = base[base.exit == "hold 10"]
    other = base[(base.exit != "hold 10") & (base.volume == "any")]
    trend = d[(d.period == "2024-26") & (d.trend == "uptrend") & (d.exit == "hold 10") & (d.volume == "any")]
    years = (
        d[(d.trend == "any") & (d.exit == "hold 10")]
        .pivot_table(index=["pattern", "volume"], columns="period", values="avg_return_per_trade")
        .reset_index()
    )
    year_rows = [
        [r["pattern"], r["volume"], *("-" if pd.isna(r.get(p)) else f"{r[p]:.2%}" for p in ("2022-23", "2024", "2025", "2026"))]
        for r in years.to_dict("records")
    ]
    cols = {
        "trades": "Trades", "win_rate": "Win rate", "avg_trade": "Avg return/trade",
        "cagr": "CAGR", "max_drawdown": "Max DD",
    }
    by_pattern = top.groupby("pattern")[list(cols)].median().reset_index()
    by_rank = top.groupby(["ranked_by", "n"])[list(cols)].median().reset_index()
    by_look = top.groupby(["lookback", "reselect_months"])[list(cols)].median().reset_index()

    def summary(frame, names, labels):
        rows = []
        for r in frame.to_dict("records"):
            rows.append(
                [*(r[n] for n in names), f"{r['trades']:.0f}", f"{r['win_rate']:.1%}",
                 f"{r['avg_trade']:.2%}", f"{r['cagr']:.1%}", f"{r['max_drawdown']:.1%}"]
            )
        return markdown([*labels, *cols.values()], rows)

    best = top[top.trades >= 100].assign(score=lambda x: x.cagr / x.max_drawdown).nlargest(10, "score")
    best_rows = [
        [r.pattern, r.volume, r.exit, r.lookback, r.reselect_months, r.ranked_by, r.n, r.trades,
         f"{r.win_rate:.1%}", f"{r.avg_trade:.2%}", f"{r.cagr:.1%}", f"{r.max_drawdown:.1%}",
         f"{r.return_2024:.1%}", f"{r.return_2025:.1%}", f"{r.return_2026:.1%}"]
        for r in best.itertuples()
    ]
    now = now.assign(score=(now.past_win_rate * now.past_trades + 2) / (now.past_trades + 4))
    now_rows = [
        [r.symbol, r.pattern, r.signal_date, f"{r.close:.2f}", f"{r.stop:.2f}", f"{r.relative_volume:.1f}x",
         "yes" if r.uptrend else "no",
         "not entered" if pd.isna(r.return_since_entry) else f"{r.return_since_entry:.1%}",
         r.past_trades, f"{r.past_win_rate:.0%}", f"{r.past_avg_return:.1%}"]
        for r in now.sort_values("score", ascending=False).itertuples()
    ]
    streaks = pd.read_csv(HERE / "results/streaks.csv")
    books = pd.read_csv(HERE / "results/streak_portfolios.csv")
    pooled = streaks[(streaks.pattern == "all patterns") & (streaks.period == "2024-26")]
    streak_rows = [
        [r.exit, r.condition, r.n or "-", r.trades, f"{r.win_rate:.1%}", f"{r.avg_return:.2%}",
         f"{r.vs_same_month:+.2%}", f"{r.vs_same_month_low:+.2%} to {r.vs_same_month_high:+.2%}"]
        for r in pooled.itertuples()
    ]
    each = streaks[(streaks.exit == "hold 10") & (streaks.period == "2024-26")
                   & (streaks.condition == "after wins") & (streaks.n == 3)]
    each_rows = [
        [r.pattern, r.trades, f"{r.win_rate:.1%}", f"{r.avg_return:.2%}", f"{r.vs_same_month:+.2%}"]
        for r in each.itertuples()
    ]
    book = books[books.period == "2024-26"]
    live = pd.read_csv(HERE / "results/streak_forming_now.csv")
    live_rows = [
        [r.symbol, r.pattern, r.signal_date, f"{r.close:.2f}", f"{r.stop:.2f}", r.wins_in_a_row, r.past_trades,
         f"{r.avg_of_streak:.1%}",
         "not entered" if pd.isna(r.return_since_entry) else f"{r.return_since_entry:.1%}"]
        for r in live.itertuples()
    ]
    text = f"""# Candlestick patterns

Thirteen bullish patterns on daily bars of the combined 750, January 2024 to 24 December 2026.
Buy at the next open. Cost is 0.2% per side. Demerger-affected trades are left out.
"random day" buys on any day with the same exit: a pattern is only useful if it beats that.

Volume: **high** is above 1.5x the 20-day average on the last candle, **low** is below the average.
Exits: **hold 5** and **hold 10** sell after that many sessions. **Stop and 2R target** puts the stop at the
pattern low and the target at twice that distance, for up to 20 sessions.

## Verdict

- No pattern made a reliable profit as a portfolio. 29 of 234 variants were positive over 2024-26, the best about 4% a year, and none was positive in all of 2024, 2025 and 2026.
- Gap up (today's low above yesterday's high) beats a random day per signal, more so on low volume. A 10-slot portfolio still lost money, because signals bunch up and only a few can be bought.
- High volume did not help consistently. It helped the hammer and harami in 2024 and faded afterwards.
- Ranking stocks by their past success with a pattern did not help. The chosen stocks did slightly worse than all stocks.

**Signals** columns count every trade. **Portfolio** columns are what 10 slots could buy, most liquid first.

## Every pattern, hold 10: signals

{table(held, keys, SIGNALS)}

## Every pattern, hold 10: portfolio

{table(held, keys, PORTFOLIO)}

## Other exits

{table(other, {"pattern": "Pattern", "exit": "Exit"}, {**{k: SIGNALS[k] for k in ("signals", "win_rate", "avg_return_per_trade")}, **PORTFOLIO})}

## Only in an uptrend (above SMA200), hold 10

{table(trend, {"pattern": "Pattern"}, {**{k: SIGNALS[k] for k in ("signals", "win_rate", "avg_return_per_trade")}, **PORTFOLIO})}

## Average return per signal by period, hold 10

{markdown(["Pattern", "Volume", "2022-23", "2024", "2025", "2026"], year_rows)}

## Top n stocks by past success with the pattern

Stocks are ranked on that pattern's own trades in the previous 6, 12 or 24 months (at least 2), then traded
for 3 or 6 months. {len(top):,} runs; {(top.cagr > 0).mean():.0%} made money. Medians below.
Patterns are rare for a single stock, so these portfolios hold cash most of the time.

{summary(by_pattern, ["pattern"], ["Pattern"])}

{summary(by_rank, ["ranked_by", "n"], ["Ranked by", "n"])}

{summary(by_look, ["lookback", "reselect_months"], ["Months ranked", "Months traded"])}

### Ten best runs, picked after the fact

{markdown(["Pattern", "Volume", "Exit", "Months ranked", "Months traded", "Ranked by", "n", "Trades", "Win rate", "Avg return/trade", "CAGR", "Max DD", "2024", "2025", "2026"], best_rows)}

## After n winning trades, is the next one better?

For each stock and pattern, the next trade after the previous n all made money. Earlier trades are closed before
the new signal. "vs same month" compares with every trade of that pattern entered in the same month, with a 95%
range from resampling whole months.

**Only very slightly, and not reliably.** With a 10-session hold, three wins in a row lift the win rate from 46% to 48%
and the average from 0.06% to 0.23%, but the range against the same month includes zero. Five wins show no more
than three.

{markdown(["Exit", "Condition", "n", "Trades", "Win rate", "Avg return/trade", "vs same month", "95% range"], streak_rows)}

### By pattern, after 3 wins, hold 10

{markdown(["Pattern", "Trades", "Win rate", "Avg return/trade", "vs same month"], each_rows)}

### As a portfolio of 10 slots, all patterns, 2024-26

{table(book, {"exit": "Exit", "wins_before": "Wins required"}, PORTFOLIO)}

### Signals now on a run of 3 or more wins

{markdown(["Symbol", "Pattern", "Signal date", "Close", "Stop", "Wins in a row", "Past trades", "Avg of the run", "Since entry"], live_rows)}

## Forming now, as of 24 December 2026

Patterns completed in the last 5 sessions, on stocks with at least 5 earlier trades of the same pattern,
60% or more winners and a positive average (hold 10). Sorted by win rate shrunk towards 50%.
With thousands of stock and pattern pairs, many such records arise by chance, and the top-n test says
they do not carry forward. Treat this as a watchlist. "Stop" is the pattern low.

{markdown(["Symbol", "Pattern", "Signal date", "Close", "Stop", "Volume", "Uptrend", "Since entry", "Past trades", "Past win rate", "Past avg return"], now_rows)}

All current signals, with or without a record, are in `results/forming_now.csv`.

## Run

```bash
.env/bin/python -m strategies.research.swing.candlestick.study
.env/bin/python -m strategies.research.swing.candlestick.scan
.env/bin/python -m strategies.research.swing.candlestick.streak
.env/bin/python -m strategies.research.swing.candlestick.report
```
"""
    (HERE / "README.md").write_text(text)


if __name__ == "__main__":
    render()
