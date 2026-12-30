"""Write each strategy's README and the research index from the saved results."""

import pandas as pd

from .run import ROOT, STRATEGIES, folder, group, strategy_module

VOLUME = {"none": "Any", "high": "High (>1.5x)", "low": "Low (<1x)"}


def pct(x, digits=1):
    return "-" if pd.isna(x) else f"{x:.{digits}%}"


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def strategy_page(name):
    module = strategy_module(name)
    home = folder(name)
    signals = pd.read_csv(home / "results/signals.csv")
    years = pd.read_csv(home / "results/by_year.csv")
    runs = pd.read_csv(home / "results/portfolios.csv")
    all_rows = [
        [
            VOLUME.get(r.volume, "Control: any uptrend day"),
            r.trades,
            pct(r.win_rate),
            f"{r.avg_hold_sessions:.1f}",
            pct(r.avg_win),
            pct(r.avg_loss),
            pct(r.avg_trade, 2),
            pct(r.avg_trade_before_cost, 2),
            f"{r.profit_factor:.2f}",
        ]
        for r in signals.itertuples()
    ]
    year_rows = [
        [VOLUME[r.volume], r.year, r.trades, pct(r.win_rate), pct(r.avg_trade, 2)]
        for r in years[years.volume.isin(VOLUME)].itertuples()
    ]
    top = runs[runs.selection == "top n"]
    keys = ["ranked_by", "n", "volume"]
    grouped = top.groupby(keys, sort=False)[
        ["trades", "win_rate", "avg_hold_sessions", "avg_trade", "cagr", "max_drawdown"]
    ].mean()
    top_rows = [
        [
            {"win_rate": "Win rate", "return": "Return"}[by],
            n,
            VOLUME[volume],
            f"{r.trades:.0f}",
            pct(r.win_rate),
            f"{r.avg_hold_sessions:.1f}",
            pct(r.avg_trade, 2),
            pct(r.cagr),
            pct(r.max_drawdown),
        ]
        for (by, n, volume), r in grouped.iterrows()
    ]
    text = f"""# {module.TITLE}

{module.RULES}

Expected win rate before testing: {module.EXPECTED}. Signals use the daily close and fill at the next open. Cost is 0.2% per side. Test window: January 2024 to 24 December 2026.

## Every signal

{table(["Signal-day volume", "Trades", "Win rate", "Sessions held", "Avg win", "Avg loss", "Avg trade", "Before cost", "Profit factor"], all_rows)}

## By entry year

{table(["Volume", "Year", "Trades", "Win rate", "Avg trade"], year_rows)}

## Top n stocks

Stocks are ranked on their own trades from the previous 12 months (at least 3), then traded for the next 3 or 6 months. Each row averages those two schedules. Capital is split into n equal slots and idle slots earn nothing.

{table(["Ranked by", "n", "Volume", "Trades", "Win rate", "Sessions held", "Avg trade", "CAGR", "Max DD"], top_rows)}

Full tables are in [results](results/).
"""
    (home / "README.md").write_text(text)
    return module, signals.set_index("volume"), top


def render():
    rows, picks = [], []
    for name in STRATEGIES:
        module, s, top = strategy_page(name)
        a, high, control = s.loc["none"], s.loc["high"], s.loc["control"]
        rows.append(
            [
                f"[{module.TITLE}]({group(name)}/{name}/README.md)",
                module.EXPECTED,
                pct(a.win_rate),
                pct(high.win_rate),
                pct(control.win_rate),
                pct(a.avg_trade, 2),
                pct(high.avg_trade, 2),
                pct(control.avg_trade, 2),
                f"{a.avg_hold_sessions:.0f}",
            ]
        )
        for by, g in top[top.volume == "none"].groupby("ranked_by"):
            picks.append(
                [
                    module.TITLE,
                    {"win_rate": "Win rate", "return": "Return"}[by],
                    pct(g.win_rate.median()),
                    pct(g.cagr.median()),
                    pct(g.cagr.min()),
                    pct(g.cagr.max()),
                    pct(g.max_drawdown.median()),
                ]
            )
    text = f"""# Swing and momentum research

Folders: [swing](swing/) (dip buying and [candlestick patterns](swing/candlestick/README.md)), [momentum](momentum/) (breakout, momentum dip and [market regime](momentum/market_regime/README.md)) and `common/` (shared backtest).

Eight long-only daily setups on historical members of the combined 750 (Nifty 500, Midcap 150, Smallcap 250, Microcap 250), January 2024 to 24 December 2026.

## Result

- **Highest win rate:** Bollinger reversion, 65%, holding about 14 sessions.
- **Return per trade is thin.** The best setup makes under 1% per trade after 0.4% round-trip cost, or about 1.5% with the high-volume filter.
- **No setup is ready to trade.** Top-n results swing widely with the settings.

Filters, exits and index-by-index results, with every return metric, are in [IMPROVEMENTS.md](IMPROVEMENTS.md).

## Additional swing test

[Gap-down recovery](swing/gap_down_recovery/README.md) won 47.7% of 969 trades. High signal-day volume reduced its win rate to 42.9%.

## Every signal

"Control" uses the same exit but buys on any uptrend day, so it shows what the exit alone produces. Its holds are often shorter, so compare average trade as well as win rate.

{table(["Strategy", "Expected win rate", "Win rate", "Win rate, high volume", "Control win rate", "Avg trade", "Avg trade, high volume", "Control avg trade", "Sessions held"], rows)}

## Volume

- A signal-day volume above 1.5x the 20-day average raised the average trade in the RSI, Bollinger, double seven and down-close setups. It moved win rate by 2 points at most.
- It did not help the internal bar strength, momentum dip or breakout setups.
- The gain came mostly from 2024. It is not consistent in 2025 and 2026.
- Low volume (below the average) changed little.

## Top n, ranked by win rate or by return

Any-volume runs, n of 5, 10 or 20, reselected every 3 or 6 months (six settings per row).

{table(["Strategy", "Ranked by", "Median win rate", "Median CAGR", "Worst CAGR", "Best CAGR", "Median max DD"], picks)}

- Picking stocks by their past win rate did not raise the next period's win rate by much.
- Double seven ranked by return looks best, but it mostly loses money with a 6-month ranking window. Across 16 settings per size its median CAGR is 8% (top 5) and 6% (top 10), falling to 3% and 2% at 0.4% cost per side. See `swing/double_seven/results/robustness.csv`, built by `python -m strategies.research.swing.double_seven.robustness`.
- NIFTY 500 made 6.8% a year over the same period.

## Limits

- Three years, one market cycle, and many variants tried on the same data. The best rows are flattered by selection.
- Demergers are not price-adjusted and create a few false losses of 40% to 98%.
- Delisted stocks are missing, which flatters mean-reversion setups in particular.
- Fills assume the next open. No circuit limits, liquidity limits or taxes.
- Earlier daily setups are in the top-level `research/` folder.

## Run

```bash
.env/bin/python -m strategies.research.common.run
.env/bin/python -m strategies.research.common.report
```
"""
    (ROOT / "README.md").write_text(text)


if __name__ == "__main__":
    render()
