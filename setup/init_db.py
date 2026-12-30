"""Create the collections, validators and indexes defined in schema/. Safe to run again."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from utils import mongo

if __name__ == "__main__":
    db = mongo.connect()
    mongo.apply_schema(db)
    print(f"Database '{db.name}' is ready: {', '.join(sorted(db.list_collection_names()))}")
