"""Local Streamlit workspace for scanning and recording fills."""

import os
from datetime import date, datetime
from decimal import Decimal
from functools import partial
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from pymongo.errors import PyMongoError

from execution.ledger import DATABASE, TradeLedger, initialize
from execution.paper_portfolio import latest_portfolio
from execution.scanner import load_scan
from execution.staggered_monthly_momentum import RESULT_KEY, monthly_momentum_workspace
from strategies.nse_weekly_volume_momentum.strategy import (
    DISPLAY_NAME,
    LEDGER_KEY,
    STRATEGY_ID,
)
from strategies.staggered_monthly_momentum.strategy import DISPLAY_NAME as MONTHLY_NAME
from strategies.staggered_monthly_momentum.strategy import LEGACY_STRATEGY_ID
from strategies.staggered_monthly_momentum.strategy import STRATEGY_ID as MONTHLY_ID
from utils.market_data import snapshot
from utils.mongo import connect

LOCAL = ZoneInfo("Asia/Kolkata")
STRATEGIES = {
    STRATEGY_ID: (DISPLAY_NAME, "View opportunities"),
    MONTHLY_ID: (MONTHLY_NAME, "Open paper planner"),
}
ENTRY_STATUS_STYLES = {
    "Entry signal": "background-color: #dcfce7; color: #14532d; font-weight: 600",
    "Already held": "background-color: #dbeafe; color: #1e3a8a",
    "No quote on signal session": "background-color: #e5e7eb; color: #374151",
    "Price at or below ₹20": "background-color: #fee2e2; color: #7f1d1d",
}


def entry_status_style(status):
    if status.startswith("Waiting for "):
        return "background-color: #fef3c7; color: #78350f"
    return ENTRY_STATUS_STYLES.get(status)


@st.cache_resource
def database():
    db = connect(name=DATABASE)
    initialize(db)
    return db


@st.cache_resource(max_entries=1)
def market_scan(as_of, refresh_token, membership_path, membership_date):
    folder = snapshot(as_of, refresh=refresh_token is not None, database=DATABASE)
    if membership_path:
        if not membership_date:
            raise ValueError(
                "Set EXECUTION_MEMBERSHIP_THROUGH for the supplied membership CSV"
            )
        return load_scan(
            folder,
            as_of,
            membership=Path(membership_path),
            membership_through=date.fromisoformat(membership_date),
        )
    return load_scan(folder, as_of)


def save(action, message):
    try:
        action()
    except (ValueError, PyMongoError) as error:
        st.error(str(error))
    else:
        st.session_state.notice = message
        st.rerun()


def record_form(ledger, stock_id, symbol, today, quote=None, opportunity=False):
    with st.form(f"record-{stock_id}-{opportunity}"):
        st.markdown(f"**{symbol}**")
        first, second, third = st.columns(3)
        entered = first.date_input("Buy date", value=today, max_value=today)
        price = second.text_input(
            "Buy price (₹)", value=f"{quote:.2f}" if quote else ""
        )
        quantity = third.number_input("Quantity", min_value=1, value=1, step=1)
        if st.form_submit_button("Record buy", type="primary"):

            def add():
                if opportunity:
                    try:
                        above_floor = Decimal(price).is_finite() and Decimal(price) > 20
                    except ArithmeticError:
                        above_floor = False
                    if not above_floor:
                        raise ValueError(
                            "The strategy requires an entry fill above ₹20."
                        )
                ledger.add(stock_id, symbol, entered, price, quantity)

            save(add, f"Recorded buy for {symbol}.")


def scan_tab(scan, ledger, positions, today):
    if scan is None:
        st.info(
            "Scan data is unavailable. Open trades on the homepage still lets you manage fills."
        )
        return
    if scan.ranking_issue:
        st.warning(scan.ranking_issue)
    if scan.opportunities.empty:
        return
    held = {position["stock_id"] for position in positions}
    table = scan.opportunities.copy()
    table.loc[table["Stock ID"].isin(held), "Entry status"] = "Already held"
    st.subheader("Ranked watchlist")
    st.caption(
        "The five ranked stocks stay on the watchlist until reselection. Only "
        "green entry signals qualify. The stack uses the adjusted weekly close "
        "and weekly EMAs from the completed candle."
    )
    st.dataframe(
        table.drop(columns="Stock ID").style.map(
            entry_status_style, subset=["Entry status"]
        ),
        hide_index=True,
        width="stretch",
        column_config={
            "Close ₹": st.column_config.NumberColumn(format="%.2f"),
            "Weekly EMA10 ₹": st.column_config.NumberColumn(format="%.2f"),
            "Weekly EMA21 ₹": st.column_config.NumberColumn(format="%.2f"),
            "Weekly EMA50 ₹": st.column_config.NumberColumn(format="%.2f"),
            "Weekly RVOL": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    options = table.loc[table["Entry status"] == "Entry signal"].set_index("Symbol")
    if options.empty:
        st.info("No unheld stock in the selected basket meets the entry rules.")
        return
    if len(positions) >= 5:
        st.warning(
            "All five strategy positions are occupied. Record any exits before adding new strategy fills."
        )
        return
    symbol = st.selectbox("Record a filled opportunity", options.index)
    row = options.loc[symbol]
    st.caption(
        "The displayed price is the signal-week close. Enter the actual buy fill after it executes."
    )
    record_form(
        ledger, row["Stock ID"], symbol, today, row["Close ₹"], opportunity=True
    )


def import_trade(db, ledger, scan, today, positions):
    with st.expander("Record an existing position"):
        symbol = st.text_input("Exact NSE symbol", key="import_symbol").strip().upper()
        if not symbol:
            return
        options = list(
            db.StockInfo.find(
                {"symbol": symbol, "series": {"$in": ["EQ", "BE"]}},
                {"stockId": 1, "symbol": 1},
            )
        )
        identities = {str(x["stockId"]) for x in options if x.get("stockId")}
        if len(identities) != 1:
            st.info("This symbol has no unique EQ or BE stock ID in the database.")
            return
        stock_id = identities.pop()
        if any(row["stock_id"] == stock_id for row in positions):
            st.info("This stock is already open. Edit the existing trade below.")
            return
        quote = scan.quote(stock_id) if scan else None
        record_form(ledger, stock_id, symbol, today, quote[0] if quote else None)


def positions_tab(db, scan, ledger, positions, today):
    import_trade(db, ledger, scan, today, positions)
    if not positions:
        st.info("There are no recorded open trades.")
        return
    data = []
    for trade in positions:
        quote = scan.quote(trade["stock_id"]) if scan else None
        reason, day = scan.exit_signal(trade) if scan else ("Scan unavailable", None)
        cost = trade["entry_price"].to_decimal()
        pnl = (
            float((Decimal(str(quote[0])) - cost) * trade["quantity"])
            if quote
            else None
        )
        data.append(
            {
                "Symbol": trade["symbol"],
                "Buy date": trade["entry_date"],
                "Buy price ₹": float(cost),
                "Quantity": trade["quantity"],
                "Latest close ₹": quote[0] if quote else None,
                "Quote date": quote[1] if quote else None,
                "Gross open P&L ₹": pnl,
                "Exit status": reason,
                "Signal date": day,
            }
        )
    st.dataframe(data, hide_index=True, width="stretch")
    for trade, row in zip(positions, data):
        key = str(trade["_id"])
        entered = date.fromisoformat(trade["entry_date"])
        expanded = row["Signal date"] is not None
        with st.expander(
            f"{trade['symbol']} · {row['Exit status']}", expanded=expanded
        ):
            if expanded:
                st.caption(
                    f"Exit signal dated {row['Signal date']}. Record the actual sale fill."
                )
            edit, sell = st.columns(2)
            with edit, st.form(f"edit-{key}-{trade['version']}"):
                st.markdown("**Correct buy details**")
                buy_date = st.date_input("Buy date", entered, max_value=today)
                buy_price = st.text_input(
                    "Buy price (₹)", value=str(trade["entry_price"])
                )
                quantity = st.number_input(
                    "Quantity", min_value=1, value=trade["quantity"], step=1
                )
                if st.form_submit_button("Save changes"):
                    save(
                        partial(ledger.edit, trade, buy_date, buy_price, quantity),
                        f"Updated {trade['symbol']}.",
                    )
            with sell, st.form(f"sell-{key}-{trade['version']}"):
                st.markdown("**Record full exit**")
                exit_date = st.date_input(
                    "Sell date", today, min_value=entered, max_value=today
                )
                exit_price = st.text_input("Sell price (₹)", value="")
                if st.form_submit_button("Record sell", type="primary"):
                    save(
                        partial(ledger.close, trade, exit_date, exit_price),
                        f"Closed {trade['symbol']}.",
                    )


def history_tab(history):
    if not history:
        st.info("There are no recorded closed trades.")
        return
    rows = []
    for trade in history:
        buy = trade["entry_price"].to_decimal()
        sell = trade["exit_price"].to_decimal()
        rows.append(
            {
                "Symbol": trade["symbol"],
                "Buy date": trade["entry_date"],
                "Sell date": trade["exit_date"],
                "Buy price ₹": float(buy),
                "Sell price ₹": float(sell),
                "Quantity": trade["quantity"],
                "Gross P&L ₹": float((sell - buy) * trade["quantity"]),
            }
        )
    st.dataframe(rows, hide_index=True, width="stretch")
    st.download_button(
        "Download closed trades",
        pd.DataFrame(rows).to_csv(index=False),
        "closed-trades.csv",
        "text/csv",
    )


def select_strategy(strategy):
    if strategy != MONTHLY_ID:
        st.session_state.pop(RESULT_KEY, None)
    st.session_state.selected_strategy = strategy


def strategy_list():
    for strategy, (title, action) in STRATEGIES.items():
        with st.container(border=True):
            st.subheader(title)
            st.button(
                action,
                key=f"view-{strategy}",
                on_click=select_strategy,
                args=(strategy,),
                type="primary",
            )


def current_scan(today, *, needed=True):
    refresh = st.button(
        "Refresh market data", help="Rebuild the local snapshot from stock-data"
    )
    if refresh:
        st.session_state.market_refresh = datetime.now(LOCAL).isoformat()
    if not needed and not refresh:
        return None
    scan = None
    try:
        with st.spinner("Reading market data and evaluating the weekly strategy…"):
            scan = market_scan(
                today,
                st.session_state.get("market_refresh"),
                os.getenv("EXECUTION_MEMBERSHIP"),
                os.getenv("EXECUTION_MEMBERSHIP_THROUGH"),
            )
    except (ValueError, OSError, PyMongoError) as error:
        st.warning(f"Market scan unavailable. {error}")
    if scan:
        st.caption(
            f"Price data through {scan.last_price_date}. "
            f"Completed signal week ending {scan.week_end.date()}."
        )
    return scan


def holdings_tab(positions):
    rows = [
        {"Strategy": DISPLAY_NAME, "Type": "Recorded trade", "Symbol": position["symbol"],
         "Shares": position["quantity"], "Record date": position["entry_date"]}
        for position in positions
    ]
    try:
        db = connect()
        with db.client:
            _, latest = latest_portfolio(db)
    except PyMongoError as error:
        st.warning(f"Paper holdings unavailable. {error}")
    else:
        if latest:
            rows.extend(
                {"Strategy": MONTHLY_NAME, "Type": "Paper", "Symbol": holding["symbol"],
                 "Shares": holding["shares"], "Record date": latest["state"]["executed"]}
                for holding in latest["report"]["holdings"]
            )
            st.caption(
                f"{MONTHLY_NAME} · Paper cash ₹{latest['report']['cash_inr']:,.2f}"
            )
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("There are no recorded holdings.")


def homepage(today):
    st.title("Strategy execution")
    strategies, holdings, held, closed = st.tabs(
        ["Strategies", "Holdings", "Open trades", "Trade history"]
    )
    with strategies:
        strategy_list()
    try:
        db = database()
        ledger = TradeLedger(db, LEDGER_KEY)
        positions = ledger.open_positions()
        history = ledger.history()
    except (ValueError, PyMongoError) as error:
        st.error(f"Unable to open the execution ledger. {error}")
        with holdings:
            holdings_tab([])
        return
    with holdings:
        holdings_tab(positions)
    with held:
        st.metric("Open trades", len(positions))
        positions_tab(
            db, current_scan(today, needed=bool(positions)), ledger, positions, today
        )
    with closed:
        st.metric("Closed trades", len(history))
        history_tab(history)


def strategy_workspace(strategy, today):
    st.button("Back to homepage", on_click=select_strategy, args=(None,))
    st.title(STRATEGIES[strategy][0])
    if strategy == MONTHLY_ID:
        monthly_momentum_workspace(today)
        return
    st.caption("Weekly entry signals and manually recorded fills")
    try:
        ledger = TradeLedger(database(), LEDGER_KEY)
        positions = ledger.open_positions()
    except (ValueError, PyMongoError) as error:
        st.error(f"Unable to open the execution ledger. {error}")
        return
    scan_tab(current_scan(today), ledger, positions, today)


def main():
    st.set_page_config(page_title="Strategy execution", layout="wide")
    today = datetime.now(LOCAL).date()
    if note := st.session_state.pop("notice", None):
        st.success(note)
    strategy = st.session_state.get("selected_strategy")
    if strategy == LEGACY_STRATEGY_ID:
        strategy = MONTHLY_ID
        st.session_state.selected_strategy = strategy
    if strategy in STRATEGIES:
        strategy_workspace(strategy, today)
    else:
        homepage(today)


if __name__ == "__main__":
    main()
