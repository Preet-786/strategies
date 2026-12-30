import unittest
from datetime import date

from test_fetch import DatabaseCase

from data_fetch.index_data import snapshot, store

HEADER = ",".join(snapshot.COLUMNS) + "\n"
DAY = date(2026, 12, 24)


def line(name, day="24-12-2026", close="110", pe="20"):
    return f"{name},{day},100,120,90,{close},1,1,500,2.5,{pe},0,-\n"


class Snapshot(unittest.TestCase):
    def test_only_rows_of_the_day_and_zero_ratios_are_missing(self):
        rows = snapshot.parse(HEADER + line("Nifty 50") + line("Old", "23-12-2026") + line("Cut", close="-"), DAY)
        self.assertEqual([(r["name"], r["close"], r["pe"], r["pb"], r["div_yield"]) for r in rows],
                         [("Nifty 50", 110.0, 20.0, None, None)])
        self.assertIsNone(snapshot.parse("<html></html>", DAY))


class Save(DatabaseCase):
    def test_matches_price_return_index_and_reports_unknown_names(self):
        for index_id, kind, name in ((1, 1, "NIFTY 50"), (2, 2, "Nifty 50")):
            self.db.IndexInfo.insert_one({"index_id": index_id, "index_type": kind, "index_display_name": "NIFTY 50",
                                          "index_names": [{"index_name": name, "short_name": name}]})
        rows = snapshot.parse(HEADER + line("Nifty 50 Index") + line("New Index"), DAY)
        self.assertEqual(store.save(self.db, DAY, rows), (1, ["New Index"]))
        stored = self.db.IndexPrice.find_one()
        self.assertEqual((stored["index_id"], stored["close"], stored["short_name"]), (1, 110.0, "NIFTY 50"))
        self.assertNotIn("pb", stored)
        self.assertEqual((stored["volume"], stored["turnover"]), (500, 25_000_000.0))
        self.assertEqual(store.save(self.db, DAY, rows)[0], 0)  # nothing changed

    def test_old_name_is_used_only_where_the_close_agrees(self):
        self.db.IndexInfo.insert_one({"index_id": 1, "index_type": 1, "index_display_name": "NIFTY 50",
                                      "index_names": [{"index_name": "Nifty 50", "short_name": "Nifty 50"}]})
        for record_date, close in ((1798070400, 110.0), (1797984000, 99.0)):
            self.db.IndexPrice.insert_one({"index_id": 1, "index_type": 1, "index_name": "Nifty 50",
                                           "short_name": "Nifty 50", "record_date": record_date, "close": close})
        for day in (DAY, date(2026, 12, 23)):  # the file says 110 on both days
            rows = snapshot.parse(HEADER + line("S&P CNX Nifty", f"{day:%d-%m-%Y}"), day)
            store.save(self.db, day, rows, only=store.TRADED)
        self.assertEqual([r.get("volume") for r in self.db.IndexPrice.find().sort("record_date")], [None, 500])

    def test_volume_only_leaves_prices_alone_and_adds_no_rows(self):
        self.db.IndexInfo.insert_one({"index_id": 1, "index_type": 1, "index_display_name": "NIFTY 50",
                                      "index_names": [{"index_name": "Nifty 50", "short_name": "Nifty 50"}]})
        self.db.IndexPrice.insert_one({"index_id": 1, "index_type": 1, "index_name": "Nifty 50",
                                       "short_name": "Nifty 50", "record_date": 1798070400, "close": 99.0})
        rows = snapshot.parse(HEADER + line("Nifty 50"), DAY)
        store.save(self.db, DAY, rows, only=store.TRADED)
        stored = self.db.IndexPrice.find_one()
        self.assertEqual((stored["close"], stored["volume"], "open" in stored), (99.0, 500, False))
        store.save(self.db, date(2026, 12, 23), rows, only=store.TRADED)
        self.assertEqual(self.db.IndexPrice.count_documents({}), 1)
