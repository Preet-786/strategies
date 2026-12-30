import unittest

import numpy as np
import pandas as pd

from strategies.research.swing.candlestick.engine import trades
from strategies.research.swing.candlestick.patterns import detect


def bars(rows):
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"])


FALL = [(c + 1, c + 1.2, c - 0.2, c) for c in (120, 118, 116, 114, 112, 110, 108, 106, 104, 102, 101, 100)]


class Patterns(unittest.TestCase):
    def last(self, *candles, name):
        return detect(bars([*FALL, *candles]))[name][0][-1]

    def test_hammer_needs_a_long_lower_wick(self):
        self.assertTrue(self.last((99, 99.6, 96, 99.5), name="hammer"))
        self.assertFalse(self.last((99, 99.6, 98.8, 99.5), name="hammer"))

    def test_engulfing_covers_the_previous_body(self):
        self.assertTrue(self.last((99.5, 101.5, 99, 101.4), name="bullish_engulfing"))
        self.assertFalse(self.last((100.2, 100.9, 100, 100.8), name="bullish_engulfing"))

    def test_future_bars_do_not_change_a_signal(self):
        full = bars([*FALL, (99, 99.6, 96, 99.5), (100, 130, 99, 129)])
        for name, (signal, _) in detect(full).items():
            np.testing.assert_array_equal(signal[:13], detect(full.iloc[:13])[name][0], err_msg=name)


class Engine(unittest.TestCase):
    def run_one(self, high, low, **exit_):
        n = len(high)
        flat = np.full(n, 100.0)
        signal = np.arange(n) == 0
        return trades(np.arange(n), flat, np.array(high, float), np.array(low, float), flat,
                      signal, np.full(n, 95.0), **exit_)

    def test_time_exit_at_the_open_after_the_hold(self):
        self.assertEqual(self.run_one([100] * 5, [100] * 5, hold=2), [(1, 3, 100.0, 100.0, "time")])

    def test_target_is_twice_the_risk(self):
        self.assertEqual(self.run_one([100, 100, 111], [100, 100, 99], hold=20, reward=2.0),
                         [(1, 2, 100.0, 110.0, "target")])

    def test_stop_wins_a_shared_bar(self):
        self.assertEqual(self.run_one([100, 120], [100, 90], hold=20, reward=2.0),
                         [(1, 1, 100.0, 95.0, "stop")])



class Streak(unittest.TestCase):
    def test_counts_only_earlier_trades_of_the_same_stock(self):
        from strategies.research.swing.candlestick.streak import with_history

        t = pd.DataFrame(
            {"stock": [1, 1, 1, 1, 2], "entry": [1, 2, 3, 4, 1], "exit": [2, 3, 4, 5, 2],
             "entry_price": 100.0, "exit_price": [110.0, 120.0, 90.0, 130.0, 110.0]}
        )
        out = with_history(t)
        self.assertEqual(list(out.wins_before), [0, 1, 2, 0, 0])
        self.assertEqual(list(out.losses_before), [0, 0, 0, 1, 0])


if __name__ == "__main__":
    unittest.main()
