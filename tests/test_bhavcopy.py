import unittest
from datetime import date, datetime
from unittest import mock

from test_fetch import DatabaseCase, price

from data_fetch.stock_data import bhavcopy, store

HEADER = ("SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, LAST_PRICE, "
          "CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER\n")
DAY = date(2026, 1, 2)


def line(symbol, series="EQ", day="02-Jan-2026", close="11.00"):
    return f"{symbol}, {series}, {day}, 10.00, 10.50, 12.00, 9.00, {close}, {close}, 11.00, 100, 1.50, 5, 100, 100.00\n"


class Parse(unittest.TestCase):
    def test_equity_rows_of_the_requested_day(self):
        text = HEADER + line("AAA", "N6", close="1200.00") + line("AAA") + line("BBB", day="01-Jan-2026")
        rows = bhavcopy.parse(text, DAY)
        self.assertEqual(list(rows), ["AAA"])
        self.assertEqual((rows["AAA"]["close"], rows["AAA"]["volume"], rows["AAA"]["turnover"]),
                         (11.0, 100, 150000.0))


class Series(unittest.TestCase):
    def test_bz_is_kept_but_eq_and_be_come_first(self):
        text = HEADER + line("AAA", "BZ", close="1") + line("AAA", "BE", close="2") + line("BBB", "BZ")
        rows = bhavcopy.parse(text, DAY)
        self.assertEqual({s: r["series"] for s, r in rows.items()}, {"AAA": "BE", "BBB": "BZ"})

    def test_stocks_of_a_series_come_from_the_latest_file(self):
        files = {DAY: HEADER + line("AAA") + line("BBB", "BZ")}
        with mock.patch.object(bhavcopy, "download", files.get):
            self.assertEqual(bhavcopy.listed("BZ", date(2026, 1, 5)), {"BBB": {"series": "BZ"}})
            with self.assertRaises(ValueError):
                bhavcopy.listed("BZ", date(2026, 3, 1))


class Fill(DatabaseCase):
    def test_only_missing_rows_are_added_under_the_current_symbol(self):
        store.update_symbols(self.db, {"NEW": {"series": "EQ"}, "BBB": {"series": "EQ"}},
                             [("OLD", "NEW", datetime(2026, 2, 1))])
        store.upsert_prices(self.db, [price("BBB", datetime(2026, 1, 2))])
        files = {DAY: HEADER + line("OLD") + line("BBB", close="99.00") + line("NEW", close="50.00")}
        with mock.patch.object(bhavcopy, "download", files.get):
            added, failures = bhavcopy.fill(self.db, date(2026, 1, 1), date(2026, 1, 3))
        self.assertEqual((sum(added.values()), failures), (1, []))
        rows = {r["symbol"]: r["close"] for r in self.db.StockPriceDaily.find()}
        # NEW was still called OLD then; BBB's stored row is left alone.
        self.assertEqual(rows, {"NEW": 11.0, "BBB": 1.5})


    def test_excel_file_falls_back_to_the_old_bhavcopy_and_a_bad_day_is_reported(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        files = {DAY: "PK\x03\x04\r\x00junk", date(2026, 1, 3): "PK\x03\x04"}
        old = ("SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,\n"
               "AAA,EQ,10.5,12,9,11,11,10,100,1500.5,02-JAN-2026,\n")
        with mock.patch.object(bhavcopy, "download", files.get), \
                mock.patch.object(bhavcopy, "download_old", {DAY: old}.get):
            added, failures = bhavcopy.fill(self.db, DAY, date(2026, 1, 3))
        self.assertEqual((added, len(failures)), ({"AAA": 1}, 1))
        row = self.db.StockPriceDaily.find_one()
        self.assertEqual((row["close"], row["volume"], row["turnover"]), (11.0, 100, 1500.5))


if __name__ == "__main__":
    unittest.main()
