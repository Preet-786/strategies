import unittest

import numpy as np
import pandas as pd

from strategies.research.common.backtest import portfolio, rank_stocks, stock_trades

A = lambda *x: np.array(x, dtype=float)
FLAG = lambda n, *at: np.isin(np.arange(n), at)


class StockTrades(unittest.TestCase):
    def test_fills_at_next_open_after_entry_and_exit_signals(self):
        t = stock_trades(np.arange(4), A(10, 11, 12, 13), A(10, 11, 12, 13), A(10, 11, 12, 13),
                         A(10, 11, 12, 13), FLAG(4, 0), FLAG(4, 2), max_hold=10)
        self.assertEqual(t, [(1, 3, 11.0, 13.0, "signal")])

    def test_order_expires_when_the_next_session_is_missing(self):
        day = np.array([0, 2, 3, 4])
        t = stock_trades(day, *[A(10, 10, 10, 10)] * 4, FLAG(4, 0), FLAG(4), max_hold=10)
        self.assertEqual(t, [])

    def test_stop_wins_when_target_and_stop_share_a_bar(self):
        t = stock_trades(np.arange(3), A(100, 100, 100), A(100, 120, 100), A(100, 80, 100),
                         A(100, 100, 100), FLAG(3, 0), FLAG(3), max_hold=10, target=0.1, stop=0.1)
        self.assertEqual(t, [(1, 1, 100.0, 90.0, "stop")])

    def test_time_exit(self):
        flat = A(10, 10, 10, 10, 10)
        t = stock_trades(np.arange(5), flat, flat, flat, flat, FLAG(5, 0), FLAG(5), max_hold=2)
        self.assertEqual(t, [(1, 3, 10.0, 10.0, "time")])


def table(*rows):
    return pd.DataFrame(rows, columns=["stock", "entry", "exit", "entry_price", "exit_price"])


class Ranking(unittest.TestCase):
    def test_unfinished_trade_is_marked_at_cutoff_and_future_is_ignored(self):
        mark = np.full((10, 2), 100.0)
        mark[5, 0] = 50
        # Stock 0 wins only after the cutoff. Stock 1 has already won.
        t = table((0, 1, 8, 100, 200), (1, 1, 3, 100, 110), (0, 7, 9, 100, 300))
        for by in ("win_rate", "return"):
            top = rank_stocks(t, mark, 0, 5, np.array([True, True]), by=by, n=1,
                              min_trades=1, cost=0)
            self.assertEqual(list(top), [1])


class Portfolio(unittest.TestCase):
    def test_slot_cap_prefers_liquid_names_and_marks_equity(self):
        mark = np.full((4, 2), 10.0)
        t = table((0, 1, 3, 10, 12), (1, 1, 3, 10, 20))
        priority = np.tile([1.0, 2.0], (4, 1))
        equity, taken = portfolio(t, mark, 1, 4, slots=1, cost=0, priority=priority)
        self.assertEqual(taken, [1])
        np.testing.assert_allclose(equity, [1, 1, 2])


if __name__ == "__main__":
    unittest.main()
