import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from bson import ObjectId
from bson.int64 import Int64
from pymongo.errors import DuplicateKeyError, WriteError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data_fetch.stock_data import bhavcopy, adjust, fetch, nse_mcp, store, symbol_changes
from utils import mongo

TEST_DB = "stock-data-unittest"
TODAY = date(2026, 12, 26)


def action(ex, kind="SPLIT", factor=0.5, purpose="Face Value Split"):
    return {"exDate": ex, "actionType": kind, "adjustmentFactor": factor, "purpose": purpose}


def price(symbol="AAA", day=datetime(2026, 12, 24), **over):
    return {"symbol": symbol, "series": "EQ", "date": day, "open": 1.0, "high": 2.0, "low": 0.5,
            "close": 1.5, "prevClose": 1.0, "volume": Int64(10), "turnover": 15.0, **over}


def bar(day="2026-12-24", series="EQ"):
    return {"series": series, "date": day, "open": 1, "high": 2, "low": 0.5, "close": 1.5,
            "prevClose": 1, "volume": 10, "totalTradedValue": 15}


class Client(unittest.TestCase):
    def test_full_search_result_is_split(self):
        def fake(url, tool, args):
            prefix = args["symbolFilter"]
            if prefix == "A":
                return {"stocks": [{"symbol": f"A{i}", "series": "EQ"} for i in range(500)]}
            if prefix == "AZ":
                return {"stocks": [{"symbol": "AZLAST", "series": "BE"}, {"symbol": "AZBL", "series": "BL"},
                                   {"symbol": "AZETFINAV", "series": "EQ"}]}
            return {"stocks": []}

        with mock.patch.object(nse_mcp, "call", fake):
            found = nse_mcp.equity_symbols()
        self.assertEqual(len(found), 501)
        self.assertIn("AZLAST", found)
        self.assertNotIn("AZBL", found)
        self.assertNotIn("AZETFINAV", found)  # indicative ETF value, not a traded stock

    def test_unlisted_window_is_empty_but_other_errors_raise(self):
        with mock.patch.object(nse_mcp, "call", return_value={"error": "Symbol not found: AAA"}):
            self.assertEqual(nse_mcp.history("AAA", date(2022, 1, 1)), [])
        with mock.patch.object(nse_mcp, "call", return_value={"error": "backend down"}):
            with self.assertRaises(nse_mcp.McpError):
                nse_mcp.history("AAA", date(2022, 1, 1))

    def test_months_back(self):
        self.assertEqual(nse_mcp.months_back(date(2026, 5, 31), 3), date(2026, 2, 28))
        self.assertEqual(nse_mcp.months_back(date(2026, 2, 15), 3), date(2025, 11, 15))


class DatabaseCase(unittest.TestCase):
    def setUp(self):
        self.db = mongo.connect(name=TEST_DB)
        self.db.client.drop_database(TEST_DB)
        mongo.apply_schema(self.db)
        patcher = mock.patch.object(nse_mcp, "corporate_actions", return_value=[])
        patcher.start()
        self.addCleanup(patcher.stop)
        listed = mock.patch.object(bhavcopy, "listed", return_value={})
        listed.start()
        self.addCleanup(listed.stop)
        changes = mock.patch.object(symbol_changes, "load", return_value=[])
        changes.start()
        self.addCleanup(changes.stop)

    def tearDown(self):
        self.db.client.drop_database(TEST_DB)
        self.db.client.close()


class Database(DatabaseCase):
    def test_schema_rejects_bad_and_duplicate_documents(self):
        mongo.apply_schema(self.db)  # running setup twice is safe
        good = price(stockId=ObjectId(), updatedAt=datetime(2026, 12, 24),
                     **adjust.adjusted_fields(price(), [], TODAY))
        with self.assertRaises(WriteError):
            self.db.StockPriceDaily.insert_one({**good, "close": "1.5"})
        self.db.StockPriceDaily.insert_one(dict(good))
        with self.assertRaises(DuplicateKeyError):
            self.db.StockPriceDaily.insert_one(dict(good))

    def test_upsert_never_replaces_a_value_with_null(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        store.upsert_prices(self.db, [price()])
        store.upsert_prices(self.db, [price(close=9.0, turnover=None)])
        stored = list(self.db.StockPriceDaily.find())
        self.assertEqual([(d["close"], d["turnover"]) for d in stored], [(9.0, 15.0)])

    def test_empty_symbol_list_changes_nothing(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        with self.assertRaises(ValueError):
            store.update_symbols(self.db, {})
        self.assertTrue(self.db.StockInfo.find_one({"symbol": "AAA"})["isActive"])

    def test_failed_symbol_is_not_marked_loaded(self):
        def history(symbol, end):
            if symbol == "BAD" and end < date(2026, 1, 1):
                raise nse_mcp.McpError("boom")
            return [bar()]

        symbols = {"BAD": {"series": "EQ"}, "GOOD": {"series": "EQ"}}
        with mock.patch.object(nse_mcp, "equity_symbols", return_value=symbols), \
                mock.patch.object(nse_mcp, "history", history), \
                mock.patch.object(mongo, "connect", return_value=mongo.connect(name=TEST_DB)):
            self.assertEqual(fetch.main(["historical"]), 1)
        loaded = {d["symbol"]: "historyLoadedAt" in d for d in self.db.StockInfo.find()}
        self.assertEqual(loaded, {"BAD": False, "GOOD": True})
        self.assertEqual(self.db.StockInfo.find_one({"symbol": "GOOD"})["lastDate"], datetime(2026, 12, 24))

    def test_daily_confirms_quotes_that_differ_from_the_live_feed(self):
        live = {s: {"series": "EQ", "latestTimestamp": "2026-12-24 16:00:28", "value": 2.0, "volume": 10}
                for s in ("SAME", "OLD", "BLOCK")}
        quote = {"open": 1, "high": 2, "low": 0.5, "close": 1.5, "prev_close": 1, "volume": 10}
        quotes = [{**quote, "symbol": "SAME", "date": "2026-12-24"},
                  {**quote, "symbol": "OLD", "date": "2026-12-20"},
                  {**quote, "symbol": "BLOCK", "date": "2026-12-24", "volume": 3}]
        asked = []

        def history(symbol, end):
            asked.append(symbol)
            return [bar("2026-12-20")] if symbol == "OLD" else [bar(series="BL")]

        with mock.patch.object(nse_mcp, "equity_symbols", return_value=live), \
                mock.patch.object(nse_mcp, "quotes", return_value=quotes), \
                mock.patch.object(nse_mcp, "history", history), \
                mock.patch.object(fetch.index_constituents, "refresh_due_indexes", return_value=[]) as refresh_indexes, \
                mock.patch.object(mongo, "connect", return_value=mongo.connect(name=TEST_DB)):
            self.assertEqual(fetch.main(["daily"]), 0)
        refresh_indexes.assert_called_once()
        stored = {d["symbol"]: (d["date"].day, d.get("turnover")) for d in self.db.StockPriceDaily.find()}
        self.assertEqual(stored, {"SAME": (24, 2e7), "OLD": (20, 15.0)})
        self.assertEqual(sorted(asked), ["BLOCK", "OLD"])


class Adjustment(DatabaseCase):
    def rows(self):
        return {d["date"].day: d for d in self.db.StockPriceDaily.find({"symbol": "AAA"})}

    def add_prices(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        store.upsert_prices(self.db, [
            price(day=datetime(2026, 12, d), open=o, high=o, low=o, close=o, prevClose=p, volume=Int64(10))
            for d, o, p in ((21, 100.0, 100.0), (22, 50.0, 100.0), (23, 52.0, 50.0))])

    def test_only_real_share_changes_adjust(self):
        found = adjust.adjustments([
            action("2026-01-05"), action("2026-01-05"),
            action("2025-06-01", "BONUS", 0.5, "Bonus 1:1"),
            action("2025-07-01", "BONUS", 0.2, "Scheme Of Arrangement - Bonus Ncrps 4:1"),
            action("2025-08-01", "DIVIDEND", 1.0, "Dividend - Rs 5 Per Share"),
            action("2025-09-01", "OTHER", 1.0, "Consolidation Of Equity Shares From Re 1 Per Share To Rs 10 Per Share"),
            action("2025-10-01", "OTHER", 1.0, "Demerger")])
        self.assertEqual([(a["exDate"].date().isoformat(), a["factor"]) for a in found],
                         [("2025-06-01", 0.5), ("2025-09-01", 10.0), ("2026-01-05", 0.5)])

    def test_rows_before_the_ex_date_are_adjusted(self):
        self.add_prices()
        with mock.patch.object(nse_mcp, "corporate_actions", return_value=[action("2026-12-22")]):
            adjust.refresh(self.db, ["AAA"], TODAY)
            adjust.refresh(self.db, ["AAA"], date(2027, 1, 30))  # repeating changes nothing
        rows = self.rows()
        self.assertEqual([rows[d]["adjClose"] for d in (21, 22, 23)], [50.0, 50.0, 52.0])
        self.assertEqual([rows[d]["adjPrevClose"] for d in (21, 22, 23)], [50.0, 50.0, 50.0])
        self.assertEqual([rows[d]["adjVolume"] for d in (21, 22, 23)], [20, 10, 10])
        self.assertEqual([rows[d]["close"] for d in (21, 22, 23)], [100.0, 50.0, 52.0])

    def test_new_rows_use_stored_adjustments(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        with mock.patch.object(nse_mcp, "corporate_actions", return_value=[action("2026-12-22")]):
            adjust.refresh(self.db, ["AAA"], TODAY)
        self.add_prices()
        self.assertEqual(self.rows()[21]["adjClose"], 50.0)

    def test_announced_split_applies_once_its_date_arrives(self):
        self.add_prices()
        with mock.patch.object(nse_mcp, "corporate_actions", return_value=[action("2026-12-28")]):
            adjust.refresh(self.db, ["AAA"], TODAY)
            self.assertEqual(self.rows()[23]["adjClose"], 52.0)
            adjust.refresh(self.db, ["AAA"], date(2026, 12, 28))
        self.assertEqual(self.rows()[23]["adjClose"], 26.0)

    def test_failed_lookup_is_retried_next_time(self):
        self.add_prices()
        with mock.patch.object(nse_mcp, "corporate_actions", side_effect=nse_mcp.McpError("down")):
            failures = adjust.refresh(self.db, ["AAA"], TODAY)
        self.assertEqual(len(failures), 1)
        self.assertNotIn("actionsCheckedAt", self.db.StockInfo.find_one({"symbol": "AAA"}))

    def run_historical(self, history, **actions):
        with mock.patch.object(nse_mcp, "equity_symbols", return_value={"AAA": {"series": "EQ"}}), \
                mock.patch.object(nse_mcp, "history", history), \
                mock.patch.object(nse_mcp, "corporate_actions", **actions), \
                mock.patch.object(mongo, "connect", return_value=mongo.connect(name=TEST_DB)):
            code = fetch.main(["historical"])
        return code, "historyLoadedAt" in self.db.StockInfo.find_one({"symbol": "AAA"})

    def test_symbol_is_not_complete_without_its_corporate_actions(self):
        code, loaded = self.run_historical(lambda s, e: [bar()], side_effect=nse_mcp.McpError("down"))
        self.assertEqual((code, loaded), (1, False))

    def test_symbol_with_no_prices_is_not_complete(self):
        self.assertEqual(self.run_historical(lambda s, e: [], return_value=[]), (0, False))

    def test_malformed_action_fails_only_its_symbol(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        with mock.patch.object(nse_mcp, "corporate_actions", return_value=[action("2026-01-01", factor=None)]):
            self.assertEqual(len(adjust.refresh(self.db, ["AAA"], TODAY)), 1)

    def test_new_rows_use_the_local_date(self):
        """A run just after midnight on an ex-date: UTC is still the day before."""
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        today = date.today()
        with mock.patch.object(nse_mcp, "corporate_actions", return_value=[action(today.isoformat())]):
            adjust.refresh(self.db, ["AAA"], today)
        yesterday_utc = datetime.combine(today - timedelta(days=1), datetime.min.time(), timezone.utc)
        with mock.patch.object(store, "_now", return_value=yesterday_utc):
            store.upsert_prices(self.db, [price(day=datetime(2020, 1, 1))])
        self.assertEqual(self.db.StockPriceDaily.find_one()["adjFactor"], 0.5)


CHANGES = """NAME OF THE COMPANY,OLD SYMBOL,NEW SYMBOL,EFFECTIVE DATE
Acme, Ltd,OLDEST,OLD,01-MAR-2023
Acme Ltd,OLD,AAA,09-APR-2025
Other Ltd,AAA,ZZZ,01-JAN-2020
"""


class Renames(DatabaseCase):
    def test_chain_of_old_symbols(self):
        changes = symbol_changes.parse(CHANGES)
        self.assertEqual(symbol_changes.previous("AAA", changes), [
            {"symbol": "OLD", "from": datetime(2023, 3, 1), "until": datetime(2025, 4, 9)},
            {"symbol": "OLDEST", "from": None, "until": datetime(2023, 3, 1)}])
        self.assertEqual(symbol_changes.previous("NEW", changes), [])

    def test_rename_keeps_the_stock_id(self):
        store.update_symbols(self.db, {"OLD": {"series": "EQ"}})
        store.upsert_prices(self.db, [price("OLD", datetime(2025, 1, 1))])
        stock_id = self.db.StockInfo.find_one()["stockId"]
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}}, symbol_changes.parse(CHANGES))
        self.assertEqual([(d["symbol"], d["stockId"]) for d in self.db.StockInfo.find()], [("AAA", stock_id)])
        self.assertEqual([(d["symbol"], d["stockId"]) for d in self.db.StockPriceDaily.find()], [("AAA", stock_id)])

    def test_history_includes_old_symbols(self):
        def history(symbol, end):
            days = {"AAA": "2026-01-05", "OLD": "2024-05-06", "OLDEST": "2022-05-06"}
            # a later company reusing the old symbol must not leak in
            return [bar(days[symbol])] + ([bar("2026-02-02")] if symbol == "OLD" else [])

        with mock.patch.object(nse_mcp, "equity_symbols", return_value={"AAA": {"series": "EQ"}}), \
                mock.patch.object(nse_mcp, "history", history), \
                mock.patch.object(symbol_changes, "load", return_value=symbol_changes.parse(CHANGES)), \
                mock.patch.object(mongo, "connect", return_value=mongo.connect(name=TEST_DB)):
            self.assertEqual(fetch.main(["historical"]), 0)
        stock_id = self.db.StockInfo.find_one()["stockId"]
        rows = self.db.StockPriceDaily.find().sort("date")
        self.assertEqual([(d["date"].year, d["symbol"], d["stockId"] == stock_id) for d in rows],
                         [(2022, "AAA", True), (2024, "AAA", True), (2026, "AAA", True)])

    def test_actions_are_stored_in_their_own_collection(self):
        store.update_symbols(self.db, {"AAA": {"series": "EQ"}})
        actions = [action("2026-01-05"), action("2026-02-05", "DIVIDEND", 1.0, "Dividend - Rs 5 Per Share")]
        with mock.patch.object(nse_mcp, "corporate_actions", return_value=actions):
            adjust.refresh(self.db, ["AAA"], TODAY)
        stock_id = self.db.StockInfo.find_one()["stockId"]
        stored = self.db.CorporateActions.find({"stockId": stock_id}).sort("exDate")
        self.assertEqual([(d["actionType"], d["priceFactor"]) for d in stored],
                         [("SPLIT", 0.5), ("DIVIDEND", 1.0)])


def trade(day, close, prev=None):
    return price(day=datetime.fromisoformat(day), close=close, prevClose=prev or close,
                 open=close, high=close, low=close)


class Inferred(DatabaseCase):
    def test_truncated_window_is_not_skipped_over(self):
        def history(symbol, end):
            if end >= date(2021, 12, 27):  # the server cuts such windows off at 27 December
                return [bar("2021-12-27")]
            return [bar("2021-12-24"), bar("2021-09-27")] if end >= date(2021, 12, 24) else []

        with mock.patch.object(nse_mcp, "history", history):
            docs = fetch.symbol_history("AAA", date(2021, 8, 1), date(2022, 2, 15))
        self.assertEqual(sorted(d["date"].strftime("%m-%d") for d in docs), ["09-27", "12-24", "12-27"])

    def test_only_clean_unexplained_splits_are_inferred(self):
        rows = [trade("2026-01-01", 1000), trade("2026-01-02", 101, 1000),   # 1:10, no action
                trade("2026-01-05", 34, 101),                                # 1:3 fall: a demerger, say
                trade("2026-03-09", 3.4, 34),                                # long suspension
                trade("2026-03-10", 0.34, 3.4)]                              # already explained
        known = [{"exDate": datetime(2026, 3, 10), "factor": 0.1, "purpose": "Split"}]
        self.assertEqual([(e["exDate"].day, e["factor"]) for e in adjust.inferred_splits(rows, known)],
                         [(2, 0.1)])

    def test_split_on_a_crash_day_is_inferred_but_not_a_demerger(self):
        rows = [trade("2026-01-01", 1000), trade("2026-01-02", 91, 1000),   # 1:10 and a 9% fall
                trade("2026-03-02", 1000), trade("2026-03-03", 47, 1000)]   # demerger
        demergers = [date(2026, 3, 3)]
        self.assertEqual([e["factor"] for e in adjust.inferred_splits(rows, [], demergers)], [0.1])

    def test_unlisted_consolidation_is_inferred_from_the_restated_previous_close(self):
        rows = [trade("2026-01-01", 13.83), trade("2026-01-02", 130.05, 138.3)]
        event, = adjust.inferred_splits(rows, [])
        self.assertEqual(event["factor"], 10)
        before, on = (adjust.adjusted_fields(r, [event], date(2026, 2, 1)) for r in rows)
        self.assertEqual((before["adjClose"], on["adjPrevClose"]), (138.3, 138.3))

    def test_inferred_split_adjusts_and_survives_a_refresh(self):
        bars = [{**bar("2026-01-01"), "close": 1000, "prevClose": 1000},
                {**bar("2026-01-02"), "close": 100, "prevClose": 1000}]
        with mock.patch.object(nse_mcp, "equity_symbols", return_value={"AAA": {"series": "EQ"}}), \
                mock.patch.object(nse_mcp, "history", lambda s, e: bars), \
                mock.patch.object(mongo, "connect", return_value=mongo.connect(name=TEST_DB)):
            self.assertEqual(fetch.main(["historical"]), 0)
        adjust.refresh(self.db, ["AAA"], date.today() + timedelta(days=30))
        stored = self.db.CorporateActions.find_one()
        self.assertEqual((stored["actionType"], stored["priceFactor"]), ("INFERRED_SPLIT", 0.1))
        first = self.db.StockPriceDaily.find_one({"date": datetime(2026, 1, 1)})
        self.assertEqual((first["close"], first["adjClose"]), (1000.0, 100.0))


class Actions(unittest.TestCase):
    def test_ampersand_encoded_and_errors_raise(self):
        with mock.patch.object(nse_mcp, "call", return_value={"actions": []}) as call:
            nse_mcp.corporate_actions("M&M", date(2021, 8, 1), TODAY)
        self.assertEqual(call.call_args.args[2]["symbol"], "M%26M")
        with mock.patch.object(nse_mcp, "call", return_value={"error": "could not be fetched"}):
            with self.assertRaises(nse_mcp.McpError):
                nse_mcp.corporate_actions("AAA", date(2021, 8, 1), TODAY)


if __name__ == "__main__":
    unittest.main()
