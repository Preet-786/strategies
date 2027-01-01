"""Streamlit workspace for the Staggered Monthly Momentum paper planner."""

import json
from datetime import date

import pandas as pd
import streamlit as st
from pymongo.errors import PyMongoError

from data_fetch.index_constituents import FETCH_ERRORS, refresh_nifty_500
from execution.paper_portfolio import (
    latest_portfolio,
    portfolio_history,
    record_execution,
)
from strategies.staggered_monthly_momentum.fills import ExecutionDraft, decimal_units
from strategies.staggered_monthly_momentum.runner import (
    load_prices,
    load_session_factors,
    membership,
    run,
)
from strategies.staggered_monthly_momentum.strategy import (
    DEFAULT_CONTRIBUTION,
    DISPLAY_NAME,
    STRATEGY_ID,
)
from utils.index_constituents import NIFTY_500_MAX_AGE_DAYS
from utils.mongo import connect

RESULT_KEY = f"{STRATEGY_ID}_result"
FILL_EDITOR_KEY = f"{STRATEGY_ID}_fills"
DRAFT_REVISION_KEY = f"{STRATEGY_ID}_draft_revision"


def read_state(upload):
    state = json.loads(upload.getvalue())
    try:
        date.fromisoformat(state["executed"])
        batches = state["batches"]
        valid = (
            isinstance(state["strategy"], str)
            and isinstance(state["month"], str)
            and 1 <= len(batches) <= 12
            and all(
                batch in {f"{month:02}" for month in range(1, 13)}
                and isinstance(slots, list)
                and len(slots) == 3
                and all(
                    type(slot["qty"]) is int
                    and slot["qty"] >= 0
                    and type(slot["cash"]) is int
                    and slot["cash"] >= 0
                    and (
                        (slot["qty"] == 0 and slot["id"] is None)
                        or (slot["qty"] > 0 and isinstance(slot["id"], str))
                    )
                    for slot in slots
                )
                for batch, slots in batches.items()
            )
        )
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Upload a valid {DISPLAY_NAME} state.json file.") from error
    if not valid:
        raise ValueError(f"Upload a valid {DISPLAY_NAME} state.json file.")
    return state


def show_plan(report, state, draft=None, *, key_prefix="momentum-plan"):
    reference = report.get("price_reference", "opening")
    if draft is not None:
        plan_label = {
            "signal_close": "close-price execution plan",
            "mixed": "execution plan",
            "opening": "opening-price plan",
        }
        st.subheader(f"{report['month']} {plan_label[reference]}")
        st.caption(f"Execution session {draft.simulated_state['executed']}.")
        price_label = (
            "Estimated open ₹" if reference == "opening" else "Reference price ₹"
        )
    elif state is None:
        st.subheader(f"{report['month']} close-price preview")
        price_label = "Signal close ₹"
    elif report["mode"] == "manual":
        st.subheader(f"{report['month']} recorded paper fills")
        st.caption(f"Execution session {state['executed']}.")
        price_label = "Fill price ₹"
    else:
        st.subheader(f"{report['month']} paper simulation")
        st.caption(f"Simulated at the {state['executed']} session open.")
        price_label = "Simulated open ₹"
    st.caption(f"Signal session {report['signal']} · {report['cost_bps']} bps per side")
    if (draft is not None or state is not None) and reference != "opening":
        st.caption(
            "Portfolio estimates use signal-session closes where opening prices are unavailable."
        )
    contribution, cash, value = st.columns(3)
    contribution.metric("Monthly contribution", f"₹{report['contribution_inr']:,.2f}")
    cash.metric("Remaining cash", f"₹{report['cash_inr']:,.2f}")
    value.metric("Portfolio value", f"₹{report['value_inr']:,.2f}")

    st.subheader("Momentum leaders")
    st.caption(f"{report['ranked_count']} eligible ranked stocks")
    if report["top3"]:
        st.dataframe(
            report["top3"],
            hide_index=True,
            column_config={
                "momentum_pct": st.column_config.NumberColumn(
                    "Momentum", format="%.2f%%"
                )
            },
        )
    else:
        st.info("No stocks qualified for the momentum ranking.")
    st.subheader(
        "Recorded fills" if report["mode"] == "manual" else "Net share changes"
    )
    if report["orders"]:
        st.dataframe(
            report["orders"],
            hide_index=True,
            column_config={
                "price_inr": st.column_config.NumberColumn(price_label, format="%.2f")
            },
        )
    else:
        st.info("No net share changes for this month.")
    st.subheader("Consolidated holdings")
    if report["holdings"]:
        st.dataframe(
            report["holdings"],
            hide_index=True,
            column_config={
                "weight_pct": st.column_config.NumberColumn(
                    "Portfolio weight", format="%.2f%%"
                )
            },
        )
    else:
        st.info("The planned portfolio holds cash.")
    st.download_button(
        "Download plan.json",
        json.dumps(report, indent=2) + "\n",
        "plan.json",
        "application/json",
        key=f"{key_prefix}-download-report",
        on_click="ignore",
    )
    if state is not None:
        st.download_button(
            "Download state.json",
            json.dumps(state, indent=2) + "\n",
            "state.json",
            "application/json",
            key=f"{key_prefix}-download-state",
            on_click="ignore",
        )


def execution_form(report, draft, revision):
    st.subheader("Execute paper trades")
    st.caption(
        "Enter fills by batch and slot. You can replace a suggested buy symbol "
        "or set a quantity to zero to leave that trade out."
    )
    rows = pd.DataFrame(draft.rows()).astype(
        {"sell_price": "float64", "buy_price": "float64"}
    )
    with st.form("momentum-execution"):
        fills = st.data_editor(
            rows,
            key=FILL_EDITOR_KEY,
            hide_index=True,
            disabled=["batch", "slot", "held_symbol", "held_shares"],
            column_config={
                "batch": "Batch",
                "slot": "Slot",
                "held_symbol": "Holding",
                "held_shares": "Shares held",
                "sell_shares": st.column_config.NumberColumn(
                    "Sell quantity", min_value=0, step=1
                ),
                "sell_price": st.column_config.NumberColumn(
                    "Sell price (₹)", min_value=0.01, step=0.01
                ),
                "buy_symbol": "Buy symbol",
                "buy_shares": st.column_config.NumberColumn(
                    "Buy quantity", min_value=0, step=1
                ),
                "buy_price": st.column_config.NumberColumn(
                    "Buy price (₹)", min_value=0.01, step=0.01
                ),
            },
        )
        if st.form_submit_button("Execute", type="primary"):
            try:
                completed = draft.execute(report, fills.to_dict("records"))
                db = connect()
                with db.client:
                    record_execution(db, *completed, expected_revision=revision)
                st.session_state[RESULT_KEY] = completed
            except (ValueError, PyMongoError) as error:
                st.error(str(error))
            else:
                st.rerun()
    if not draft.has_opening_prices:
        st.info(
            "You can enter actual fills now. The opening-price simulation is available after prices are imported."
        )
    elif draft.missing_opening_prices:
        st.info(
            "Opening-price simulation needs execution-session prices for "
            f"{', '.join(draft.missing_opening_prices)}."
        )
    elif draft.blocked:
        st.warning(
            f"Opening-price simulation unavailable for {', '.join(draft.blocked)}."
        )
    elif st.button("Simulate at session open"):
        st.session_state[RESULT_KEY] = (
            {**report, "mode": "paper"},
            draft.simulated_state,
        )
        st.rerun()


def saved_executions():
    if not st.checkbox("View saved paper executions"):
        return
    try:
        db = connect()
        with db.client:
            history = portfolio_history(db)
    except PyMongoError as error:
        st.error(f"Unable to read paper executions. {error}")
        return
    if not history:
        st.info("There are no saved paper executions.")
        return
    runs = {run["month"]: run for run in history}
    selected = runs[st.selectbox("Saved month", list(runs))]
    show_plan(
        selected["report"], selected["state"], key_prefix="saved-momentum-execution"
    )


def monthly_momentum_workspace(today):
    st.caption("Monthly paper planner · previews, manual fills and simulations")
    st.markdown(
        "Use the final completed session of the signal month after daily prices "
        "are available. Leave the execution date blank for a close-price preview, "
        "or select the following month's first session to prepare paper trades."
    )
    revision, saved = 0, None
    try:
        db = connect()
        with db.client:
            revision, saved = latest_portfolio(db)
    except PyMongoError as error:
        st.warning(f"Unable to load the saved paper portfolio. {error}")
    if saved:
        st.caption(f"Latest saved execution: {saved['state']['executed']}.")
    with st.form("staggered-monthly-momentum"):
        dates = st.columns(2)
        signal = dates[0].date_input(
            "Signal session",
            value=pd.offsets.MonthEnd().rollback(pd.Timestamp(today)).date(),
            max_value=today,
        )
        execution = dates[1].date_input(
            "Execution session (optional)",
            None,
            max_value=today,
            help="Select the first trading session of the execution month. For manual fills, select it even before opening prices are imported.",
        )
        contribution = st.number_input(
            "Monthly contribution (₹)",
            min_value=0.0,
            value=DEFAULT_CONTRIBUTION / 100,
            step=0.01,
            format="%.2f",
        )
        skip_contribution = st.checkbox(
            "Skip this month's contribution",
            help="Rebalance using the cash and holdings already in the portfolio.",
        )
        prior = None
        if saved is None:
            prior = st.file_uploader(
                "Previous month's state.json",
                type="json",
                help="Optional when starting a portfolio. Use it to continue from an existing file.",
            )
        with st.expander("Data source and trading costs"):
            snapshot = st.text_input(
                "Local market snapshot directory",
                help="Enter the folder containing prices.parquet. Leave blank to read MongoDB.",
            )
            bps = st.number_input("Cost per side (bps)", 0, 9999, 20, 1)
        plan, membership_action = st.columns(2)
        submitted = plan.form_submit_button("Run planner", type="primary")
        fetch = membership_action.form_submit_button(
            "Fetch latest Nifty 500",
            help=f"Download and save the live list if the latest snapshot is over {NIFTY_500_MAX_AGE_DAYS} days old.",
        )

    if fetch:
        try:
            with st.spinner("Checking Nifty 500 membership…"):
                db = connect()
                with db.client:
                    as_of, refreshed = refresh_nifty_500(db, today)
            if refreshed:
                st.success(f"Saved the Nifty 500 membership snapshot for {as_of}.")
            else:
                st.info(f"The Nifty 500 snapshot for {as_of} is still current.")
        except FETCH_ERRORS as error:
            st.error(f"Unable to refresh Nifty 500 membership. {error}")
    elif submitted:
        st.session_state.pop(RESULT_KEY, None)
        st.session_state.pop(FILL_EDITOR_KEY, None)
        try:
            day = pd.Timestamp(signal)
            opening = pd.Timestamp(execution) if execution else None
            month = day.to_period("M")
            if opening is not None and opening.to_period("M") != month + 1:
                raise ValueError("Execution must be in the following month")
            target = str(month + 1)
            if saved and target == saved["month"]:
                st.session_state[RESULT_KEY] = (saved["report"], saved["state"])
            elif saved and target < saved["month"]:
                raise ValueError(
                    "Open saved paper executions to view an earlier month."
                )
            else:
                state = (
                    saved["state"]
                    if saved
                    else read_state(prior)
                    if prior is not None
                    else None
                )
                st.session_state[RESULT_KEY] = prepare_plan(
                    day, opening, state, snapshot, bps, contribution, skip_contribution
                )
                st.session_state[DRAFT_REVISION_KEY] = revision
        except (ValueError, OSError, PyMongoError) as error:
            st.error(f"Unable to run the paper planner. {error}")
    if result := st.session_state.get(RESULT_KEY):
        report, state = result
        if isinstance(state, ExecutionDraft):
            show_plan(report, None, draft=state)
            execution_form(report, state, st.session_state[DRAFT_REVISION_KEY])
        else:
            show_plan(report, state)
    saved_executions()


def prepare_plan(day, opening, state, snapshot, bps, contribution, skip_contribution):
    amount = (
        0
        if skip_contribution
        else decimal_units(contribution, "contribution in rupees", 100)
    )
    month = day.to_period("M")
    with st.spinner("Reading membership and prices and running the monthly planner…"):
        constituents = membership(None, day)
        # Check all available signal-month dates even for a preview.
        last = opening if opening is not None else month.end_time.normalize()
        prices = load_prices(snapshot.strip() or None, (month - 10).start_time, last)
        factors = load_session_factors(day, opening) if opening is not None else None
        return run(
            prices,
            constituents,
            day,
            state,
            opening,
            bps,
            contribution=amount,
            prepare_execution=opening is not None,
            session_factors=factors,
        )
