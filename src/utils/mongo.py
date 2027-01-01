"""MongoDB connection and schema, shared by every part of the project."""
import json
import os
from pathlib import Path

from pymongo import MongoClient
from pymongo.errors import CollectionInvalid, OperationFailure

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schema"
DEFAULT_URI = "mongodb://localhost:12202/?directConnection=true"
DEFAULT_DB = "stock-data"


def connect(uri=None, name=None):
    client = MongoClient(uri or os.environ.get("MONGO_URI", DEFAULT_URI), serverSelectionTimeoutMS=5000)
    return client[name or os.environ.get("MONGO_DB", DEFAULT_DB)]


def apply_schema(db, *, collections=None):
    existing = set(db.list_collection_names())
    for path in sorted(SCHEMA_DIR.glob("*.json")):
        schema = json.loads(path.read_text())
        name = schema["collection"]
        if collections is not None and name not in collections:
            continue
        if name in existing:
            db.command("collMod", name, validator=schema["validator"])
        else:
            try:
                db.create_collection(name, validator=schema["validator"])
            except CollectionInvalid:
                db.command("collMod", name, validator=schema["validator"])
            except OperationFailure as error:
                if error.code != 48:  # NamespaceExists
                    raise
                db.command("collMod", name, validator=schema["validator"])
        for index in schema["indexes"]:
            db[name].create_index([tuple(key) for key in index["keys"]], unique=index["unique"])
