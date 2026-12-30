"""Stocks showing a pattern in the last sessions, with that stock's own record for it."""

import numpy as np
import pandas as pd

from ...common.backtest import net_return
from .study import COST, OUT, load, pattern_trades

SESSIONS = 5
EXIT = "hold 10"


def main():
    m, table, stocks, names = load()
    last = len(m.days) - 1
    by_stock = {s["j"]: s for s in stocks}
    rows = []
    for name in names:
        past = pattern_trades(m, stocks, name, "any", "any", EXIT)
        past = past[past.exit >= 0]
        record = past.assign(r=net_return(past.entry_price, past.exit_price, COST))
        record = record.groupby("stock").r.agg(["size", lambda x: (x > 0).mean(), "mean"])
        record.columns = ["past_trades", "past_win_rate", "past_avg_return"]
        for j, s in by_stock.items():
            if not table[last, j]:
                continue
            day = s["day"]
            for i in np.flatnonzero(s["signals"][name] & (day > last - SESSIONS)):
                entered = i + 1 < len(day)
                stats = record.loc[j] if j in record.index else None
                rows.append(
                    {
                        "symbol": m.symbols.iat[last, j],
                        "pattern": name,
                        "signal_date": m.days[day[i]].date(),
                        "close": m.raw_close[day[i], j],
                        "relative_volume": s["rvol"][i],
                        "uptrend": bool(s["uptrend"][i]),
                        "stop": s["floors"][name][i] / m.scale[day[i], j],
                        "return_since_entry": s["arrays"][3][-1] / s["arrays"][0][i + 1] - 1 if entered else np.nan,
                        "past_trades": 0 if stats is None else int(stats.past_trades),
                        "past_win_rate": np.nan if stats is None else stats.past_win_rate,
                        "past_avg_return": np.nan if stats is None else stats.past_avg_return,
                    }
                )
    out = pd.DataFrame(rows).sort_values(["past_win_rate", "past_trades"], ascending=False)
    out.to_csv(OUT / "forming_now.csv", index=False)
    good = out[(out.past_trades >= 5) & (out.past_win_rate >= 0.6) & (out.past_avg_return > 0)]
    good.to_csv(OUT / "forming_with_record.csv", index=False)
    print(f"as of {m.days[last].date()}: {len(out)} signals, {len(good)} with a winning record")


if __name__ == "__main__":
    main()
