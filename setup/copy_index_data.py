"""Copy IndexInfo and IndexPrice from another database on the same MongoDB server.

Only NSE price-return rows of IndexPrice are copied: no total-return and no BSE indices.

Existing collections are left alone unless --replace is given.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from utils import mongo

COLLECTIONS = ("IndexInfo", "IndexPrice")

def nse_price_rows(source):
    """The filter for IndexPrice. IndexInfo has no exchange field, so BSE is told by name."""
    bse = [i["index_id"] for i in source.IndexInfo.find({"index_display_name": {"$regex": "BSE|SENSEX", "$options": "i"}})]
    return {"index_type": 1, "index_id": {"$nin": bse}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="test-db-public-data")
    parser.add_argument("--replace", action="store_true", help="overwrite what is already here")
    args = parser.parse_args()

    db = mongo.connect()
    source = db.client[args.source]
    for name in COLLECTIONS:
        if source[name].estimated_document_count() == 0:
            sys.exit(f"{args.source}.{name} is empty or missing")
        if not args.replace and db[name].estimated_document_count():
            print(f"{name}: already has data, skipped (use --replace)")
            continue
        wanted = nse_price_rows(source) if name == "IndexPrice" else {}
        source[name].aggregate([{"$match": wanted}, {"$out": {"db": db.name, "coll": name}}])
        print(f"{name}: {db[name].count_documents({})} copied, of {source[name].count_documents({})}")
    mongo.apply_schema(db)
