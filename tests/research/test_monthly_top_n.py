import numpy as np
import pandas as pd

from strategies.research.swing.monthly_top_n.study import rankings

MONTH_OF_DAY = np.repeat(np.arange(4), 5)
COLUMNS = ["stock", "entry", "exit", "entry_price", "exit_price"]


def trades(*rows):
    return pd.DataFrame(rows, columns=COLUMNS)


def test_ranking_uses_only_trades_closed_in_earlier_months():
    past = [(0, 0, 1, 100, 110), (0, 2, 3, 100, 110)]
    # Stock 1 does far better, but its trades close in month 2.
    later = [(1, 1, 10, 100, 200), (1, 2, 11, 100, 200)]
    rank = rankings(trades(*past, *later), MONTH_OF_DAY, np.ones((4, 2), bool), 2, "avg_return")
    assert rank[1].tolist() == [0, 2]
    assert rank[2].tolist() == [0, 2]
    # Month 0 has left the two-month window, so stock 0 no longer ranks.
    assert rank[3].tolist() == [2, 0]


def test_ranking_drops_losers_non_members_and_old_months():
    rows = [(0, 0, 1, 100, 90), (0, 2, 3, 100, 90), (1, 0, 1, 100, 110), (1, 2, 3, 100, 110)]
    members = np.ones((4, 2), bool)
    members[2] = False
    rank = rankings(trades(*rows), MONTH_OF_DAY, members, 1, "win_rate")
    assert rank[1].tolist() == [2, 0]
    assert rank[2].tolist() == [2, 2]
    assert rank[3].tolist() == [2, 2]
