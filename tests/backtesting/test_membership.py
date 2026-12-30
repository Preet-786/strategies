"""Validate overlapping index membership, effective dates and pinned archive coverage."""

import pandas as pd
import pytest

from utils.backtesting.config import Settings
from utils.backtesting.market import Market, dated_table
from utils.backtesting.membership import SOURCE, UNION, constituents


def test_shared_stock_is_not_a_duplicate(tmp_path):
    path = tmp_path / "members.csv"
    rows = "date,stockId,universe\n2024-01-01,a,A\n2024-01-01,a,B\n2024-01-01,b,B\n2024-02-01,b,A\n"
    path.write_text(rows)
    m = Market.__new__(Market)
    m.ids = pd.Index(["a", "b"])
    m.membership = dated_table(path, membership=True)
    a = Settings(universe="A", membership=str(path))
    b = a.variant(universe="B")
    assert m.members(a, pd.Timestamp("2024-01-31")).tolist() == [True, False]
    assert m.members(a, pd.Timestamp("2024-02-01")).tolist() == [False, True]
    assert m.members(b, pd.Timestamp("2024-02-01")).tolist() == [True, True]
    with pytest.raises(ValueError, match="No A snapshot"):
        m.members(a, pd.Timestamp("2023-12-31"))
    path.write_text(rows + "2024-01-01,a,B\n")
    with pytest.raises(ValueError, match="Duplicate"):
        dated_table(path, membership=True)


def test_archive_boundaries_and_union():
    data = pd.read_csv(SOURCE, parse_dates=["valid_from", "valid_to"])
    symbols = pd.DataFrame({"symbol": ["CUPID"], "stockId": ["1"]})
    for date, index in [
        ("2026-03-29", None),
        ("2026-03-30", "NIFTY_MICROCAP_250"),
        ("2026-09-30", "NIFTY_SMALLCAP_250"),
    ]:
        members = constituents(data, pd.Timestamp(date), symbols)
        union = members[members.universe == UNION]
        assert union.symbol.nunique() == len(union) == 750
        assert set(union.symbol) == set(members[members.universe != UNION].symbol)
        assert union.stockId.notna().sum() == int(index is not None)
        matches = set(members.loc[members.stockId == "1", "universe"])
        expected = {UNION, index} if index else set()
        if index == "NIFTY_SMALLCAP_250":
            expected.add("NIFTY_500")
        assert matches == expected
