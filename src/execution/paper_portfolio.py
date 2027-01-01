"""Atomic paper portfolio snapshots and recorded monthly fills."""

from datetime import UTC, datetime

import pandas as pd
from pymongo.errors import DuplicateKeyError

from strategies.staggered_monthly_momentum.strategy import STRATEGY_ID
from utils import mongo

COLLECTION = "ExecutionPaperPortfolios"


def latest_portfolio(db):
    doc = db[COLLECTION].find_one({"_id": STRATEGY_ID}, {"runs": {"$slice": -1}})
    return (doc["revision"], doc["runs"][0]) if doc else (0, None)


def portfolio_history(db):
    doc = db[COLLECTION].find_one({"_id": STRATEGY_ID}, {"runs": 1})
    return doc["runs"][::-1] if doc else []


def record_execution(db, report, state, expected_revision):
    month = state["month"]
    if (
        report["mode"] != "manual"
        or report["month"] != month
        or state["strategy"] != STRATEGY_ID
    ):
        raise ValueError("Only a completed manual paper execution can be saved.")
    recorded = {
        "month": month,
        "report": report,
        "state": state,
        "recorded_at": datetime.now(UTC),
    }
    current = {
        "month": month,
        "holdings": report["holdings"],
        "cash_inr": report["cash_inr"],
    }
    if not expected_revision:
        mongo.apply_schema(db, collections={COLLECTION})
        try:
            db[COLLECTION].insert_one(
                {"_id": STRATEGY_ID, "revision": 1, **current, "runs": [recorded]}
            )
            return
        except DuplicateKeyError:
            pass
    else:
        previous_month = str(pd.Period(month, freq="M") - 1)
        result = db[COLLECTION].update_one(
            {
                "_id": STRATEGY_ID,
                "month": previous_month,
                "revision": expected_revision,
            },
            {"$set": current, "$push": {"runs": recorded}, "$inc": {"revision": 1}},
        )
        if result.matched_count:
            return
    raise ValueError(
        "The paper portfolio has changed. Run the planner again before executing."
    )
