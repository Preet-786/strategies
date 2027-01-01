import unittest
from datetime import date, datetime
from io import BytesIO
from unittest.mock import patch

from test_fetch import DatabaseCase

from data_fetch import index_constituents
from data_fetch.index_data import snapshot, store
from utils.index_constituents import load_equity_snapshot, save_snapshot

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


class ConstituentDownload(unittest.TestCase):
    def test_index_selects_its_official_file_and_retains_extra_members(self):
        csv = "Symbol,Series\n" + "".join(f"S{i},EQ\n" for i in range(50)) + "EXTRA,RR\n"
        response = BytesIO(csv.encode())
        with patch.object(index_constituents, "urlopen", return_value=response) as fetch:
            members, source = index_constituents.fetch_members("NIFTY_50", None)
        self.assertTrue(source.endswith("/ind_nifty50list.csv"))
        self.assertEqual(fetch.call_args.args[0].full_url, source)
        self.assertEqual(len(members), 51)
        self.assertEqual(members[-1], {"symbol": "EXTRA", "series": "RR"})


class MonthlyConstituents(DatabaseCase):
    def test_scheduled_refresh_catches_up_and_retries_only_failed_indices(self):
        indices = {"NIFTY_50": ("one.csv", 1), "NIFTY_500": ("two.csv", 1)}
        first, second = date(2027, 1, 2), date(2027, 1, 15)
        initial = ([{"symbol": "A", "series": "EQ"}], "initial.csv")
        latest = ([{"symbol": "B", "series": "EQ"}], "latest.csv")
        with (
            patch.object(index_constituents, "INDEX_FILES", indices),
            patch.object(
                index_constituents,
                "fetch_members",
                side_effect=[initial, initial, OSError("offline"), latest, latest],
            ) as fetch,
        ):
            self.assertEqual(index_constituents.refresh_due_indexes(self.db, first), [])
            self.assertEqual(index_constituents.refresh_due_indexes(self.db, date(2027, 1, 14)), [])
            self.assertEqual(
                index_constituents.refresh_due_indexes(self.db, second),
                ["NIFTY_50 constituents: offline"],
            )
            self.assertEqual(index_constituents.refresh_due_indexes(self.db, second), [])
            self.assertEqual(index_constituents.refresh_due_indexes(self.db, date(2027, 1, 30)), [])
            self.assertEqual([call.args[0] for call in fetch.call_args_list],
                             ["NIFTY_50", "NIFTY_500", "NIFTY_50", "NIFTY_500", "NIFTY_50"])
        self.assertEqual(load_equity_snapshot(self.db, first), {"A"})
        self.assertEqual(load_equity_snapshot(self.db, second), {"B"})
        self.assertEqual(load_equity_snapshot(self.db, date(2027, 1, 14), max_age_days=25), {"A"})

    def test_late_import_preserves_latest_snapshot_and_legacy_date(self):
        self.db.IndexConstituentsMonthly.insert_one({
            "index": "NIFTY_500", "month": "2026-12", "asOf": datetime(2026, 12, 31),
            "members": [{"symbol": "END", "series": "EQ"}], "source": "legacy.csv",
            "updatedAt": datetime(2026, 12, 31),
        })
        save_snapshot(self.db, "NIFTY_500", DAY, [{"symbol": "START", "series": "EQ"}], "older.csv")
        self.assertEqual(load_equity_snapshot(self.db, DAY), {"START"})
        self.assertEqual(load_equity_snapshot(self.db, date(2026, 12, 31)), {"END"})
        self.assertEqual(self.db.IndexConstituentsMonthly.find_one()["asOf"].day, 31)

    def test_upserts_each_index_and_month_independently(self):
        for index, symbol in (("NIFTY_50", "A"), ("NIFTY_100", "B")):
            save_snapshot(self.db, index, DAY, [{"symbol": symbol, "series": "EQ"}], "file.csv")
        save_snapshot(
            self.db, "NIFTY_50", DAY,
            [{"symbol": "C", "series": "EQ"}, {"symbol": "R", "series": "RR"}], "file.csv",
        )
        self.assertEqual(self.db.IndexConstituentsMonthly.count_documents({}), 2)
        self.assertEqual(load_equity_snapshot(self.db, DAY, index="NIFTY_50"), {"C"})
        self.assertEqual(load_equity_snapshot(self.db, DAY, index="NIFTY_100"), {"B"})
        saved = self.db.IndexConstituentsMonthly.find_one({"index": "NIFTY_50"})
        self.assertEqual(len(saved["members"]), 2)

    def test_refresh_downloads_only_when_latest_snapshot_is_over_25_days_old(self):
        old_members = [{"symbol": "A", "series": "EQ"}]
        new_members = [{"symbol": "B", "series": "EQ"}]
        save_snapshot(self.db, "NIFTY_500", DAY, old_members, "old.csv")
        session = date(2027, 1, 19)
        with (
            patch.object(index_constituents, "latest_price_date", return_value=session),
            patch.object(
                index_constituents, "fetch_members", return_value=(new_members, "new.csv")
            ) as download,
        ):
            self.assertEqual(
                index_constituents.refresh_nifty_500(self.db, date(2027, 1, 18)),
                (DAY, False),
            )
            download.assert_not_called()
            self.assertEqual(index_constituents.refresh_nifty_500(self.db, session), (session, True))
            self.assertEqual(index_constituents.refresh_nifty_500(self.db, session), (session, False))
            download.assert_called_once_with("NIFTY_500", None)
        self.assertEqual(load_equity_snapshot(self.db, DAY), {"A"})
        self.assertEqual(
            load_equity_snapshot(self.db, date(2027, 1, 29), max_age_days=25), {"B"}
        )
        with self.assertRaisesRegex(ValueError, "No Nifty 500 monthly snapshot"):
            load_equity_snapshot(self.db, date(2027, 1, 18), max_age_days=25)

    def test_missing_snapshot_fetches_and_saves_to_mongodb(self):
        members = [{"symbol": "A", "series": "EQ"}]
        with (
            patch.object(index_constituents, "latest_price_date", return_value=DAY),
            patch.object(index_constituents, "fetch_members", return_value=(members, "live.csv")),
        ):
            self.assertEqual(index_constituents.refresh_nifty_500(self.db, DAY), (DAY, True))
        self.assertEqual(load_equity_snapshot(self.db, DAY), {"A"})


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
