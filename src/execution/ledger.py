"""A single MongoDB ledger backs the execution views."""

from datetime import UTC, date, datetime
from decimal import Decimal, DecimalException

from bson import ObjectId
from bson.decimal128 import Decimal128
from pymongo.errors import CollectionInvalid, DuplicateKeyError, OperationFailure

from utils.mongo import connect

DATABASE = "stock-data"
LEDGER = "ExecutionTrades"
OPEN = "ExecutionOpenTrades"
HOLDINGS = "ExecutionHoldings"
HISTORY = "ExecutionTradeHistory"
BUY_FIELDS = {
    "entry_date": {"bsonType": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
    "entry_price": {"bsonType": "decimal", "minimum": 0, "exclusiveMinimum": True},
    "quantity": {"bsonType": ["int", "long"], "minimum": 1},
}
SELL_FIELDS = {
    "exit_date": BUY_FIELDS["entry_date"],
    "exit_price": BUY_FIELDS["entry_price"],
}
VALIDATOR = {
    "$and": [
        {
            "$jsonSchema": {
                "bsonType": "object",
                "required": [
                    "strategy",
                    "stock_id",
                    "symbol",
                    "status",
                    "version",
                    "created_at",
                    "updated_at",
                    *BUY_FIELDS,
                ],
                "properties": {
                    "strategy": {"bsonType": "string"},
                    "stock_id": {"bsonType": "string"},
                    "symbol": {"bsonType": "string"},
                    "status": {"enum": ["open", "closed"]},
                    "version": {"bsonType": "int", "minimum": 1},
                    "created_at": {"bsonType": "date"},
                    "updated_at": {"bsonType": "date"},
                    **BUY_FIELDS,
                    **SELL_FIELDS,
                },
            }
        },
        {
            "$or": [
                {
                    "status": "open",
                    "exit_date": {"$exists": False},
                    "exit_price": {"$exists": False},
                },
                {
                    "status": "closed",
                    "exit_date": {"$exists": True},
                    "exit_price": {"$exists": True},
                    "$expr": {"$gte": ["$exit_date", "$entry_date"]},
                },
            ]
        },
    ]
}
VIEWS = {
    OPEN: [{"$match": {"status": "open"}}],
    HOLDINGS: [
        {"$match": {"status": "open"}},
        {
            "$project": {
                "strategy": 1,
                "stock_id": 1,
                "symbol": 1,
                "entry_date": 1,
                "entry_price": 1,
                "quantity": 1,
                "capital_deployed": {"$multiply": ["$entry_price", "$quantity"]},
            }
        },
    ],
    HISTORY: [{"$match": {"status": "closed"}}],
}


class TradeConflict(ValueError):
    """A duplicate position or a stale edit."""


def initialize(db):
    """Create the ledger and read-only views without rewriting market collections."""
    try:
        db.create_collection(LEDGER, validator=VALIDATOR)
    except CollectionInvalid:
        pass
    except OperationFailure as error:
        if error.code != 48:  # NamespaceExists
            raise
    db[LEDGER].create_index(
        [("strategy", 1), ("stock_id", 1)],
        name="one_open_trade_per_stock",
        unique=True,
        partialFilterExpression={"status": "open"},
    )
    db[LEDGER].create_index(
        [("strategy", 1), ("status", 1), ("updated_at", -1)], name="trade_history"
    )
    existing = {row["name"]: row for row in db.list_collections()}
    for name, pipeline in VIEWS.items():
        if name in existing:
            options = existing[name].get("options", {})
            if options.get("viewOn") != LEDGER or options.get("pipeline") != pipeline:
                raise ValueError(f"{name} already exists with a different definition")
        else:
            try:
                db.command("create", name, viewOn=LEDGER, pipeline=pipeline)
            except OperationFailure as error:
                if error.code != 48:
                    raise
                saved = next(db.list_collections(filter={"name": name})).get(
                    "options", {}
                )
                if saved.get("viewOn") != LEDGER or saved.get("pipeline") != pipeline:
                    raise ValueError(
                        f"{name} already exists with a different definition"
                    ) from error


def price(value):
    try:
        result = Decimal(str(value))
        if result.is_finite() and result > 0:
            return Decimal128(result)
    except (DecimalException, ValueError, OverflowError):
        pass
    raise ValueError("Price must be a finite positive number")


def buy_fields(day, buy_price, quantity):
    if type(day) is not date:
        raise ValueError("A fill date is required")
    if type(quantity) is not int or not 1 <= quantity <= 2**63 - 1:
        raise ValueError("Quantity must be a positive whole number")
    return {
        "entry_date": day.isoformat(),
        "entry_price": price(buy_price),
        "quantity": quantity,
    }


class TradeLedger:
    def __init__(self, db, strategy):
        self.db = db
        self.strategy = strategy

    def open_positions(self):
        return list(
            self.db[OPEN].find({"strategy": self.strategy}).sort("entry_date", 1)
        )

    def history(self):
        return list(
            self.db[HISTORY].find({"strategy": self.strategy}).sort("exit_date", -1)
        )

    def add(self, stock_id, symbol, day, buy_price, quantity):
        now = datetime.now(UTC)
        try:
            result = self.db[LEDGER].insert_one(
                {
                    "strategy": self.strategy,
                    "stock_id": str(ObjectId(stock_id)),
                    "symbol": symbol,
                    "status": "open",
                    "version": 1,
                    "created_at": now,
                    "updated_at": now,
                    **buy_fields(day, buy_price, quantity),
                }
            )
        except DuplicateKeyError as error:
            raise TradeConflict(f"{symbol} already has an open trade") from error
        return result.inserted_id

    def update(self, trade, fields):
        saved = self.db[LEDGER].update_one(
            {
                "_id": trade["_id"],
                "strategy": self.strategy,
                "status": "open",
                "version": trade["version"],
            },
            {
                "$set": fields | {"updated_at": datetime.now(UTC)},
                "$inc": {"version": 1},
            },
        )
        if not saved.matched_count:
            raise TradeConflict(
                "This trade changed in another session. Reload before saving."
            )

    def edit(self, trade, day, buy_price, quantity):
        self.update(trade, buy_fields(day, buy_price, quantity))

    def close(self, trade, day, sell_price):
        if type(day) is not date or day.isoformat() < trade["entry_date"]:
            raise ValueError("Exit date must be on or after the entry date")
        self.update(
            trade,
            {
                "status": "closed",
                "exit_date": day.isoformat(),
                "exit_price": price(sell_price),
            },
        )


if __name__ == "__main__":
    database = connect(name=DATABASE)
    try:
        initialize(database)
        print("Execution ledger and views are ready in stock-data")
    finally:
        database.client.close()
