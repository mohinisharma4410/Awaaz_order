"""SQLite storage: catalog_items and orders. Survives restarts and page refreshes."""
import json
import os
import sqlite3
import time
import uuid

from catalog_seed import SEED_CATALOG

DB_PATH = os.environ.get("AWAAZ_DB", os.path.join(os.path.dirname(__file__), "..", "data", "awaaz.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS catalog_items (
    id       TEXT PRIMARY KEY,
    name     TEXT NOT NULL,
    unit     TEXT NOT NULL,          -- kg | litre | packet | piece
    price    REAL NOT NULL,          -- rupees per unit
    in_stock INTEGER NOT NULL DEFAULT 1,
    aliases  TEXT NOT NULL DEFAULT '[]'  -- JSON list
);
CREATE TABLE IF NOT EXISTS orders (
    id              TEXT PRIMARY KEY,
    customer_name   TEXT NOT NULL,
    language        TEXT,
    transcript      TEXT,
    audio_reference TEXT,
    items           TEXT NOT NULL,   -- JSON list
    total           REAL NOT NULL,
    delivery_time   TEXT,
    status          TEXT NOT NULL,   -- New | Confirmed | Packed | Delivered | Rejected
    needs_check     INTEGER NOT NULL DEFAULT 0,
    created_at      REAL NOT NULL
);
"""


def connect():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init():
    with connect() as con:
        con.executescript(SCHEMA)
        empty = con.execute("SELECT COUNT(*) FROM catalog_items").fetchone()[0] == 0
    if empty:
        seed_catalog()
        return True
    return False


def seed_catalog():
    with connect() as con:
        con.execute("DELETE FROM catalog_items")
        for i, item in enumerate(SEED_CATALOG, start=1):
            con.execute("INSERT INTO catalog_items VALUES (?,?,?,?,?,?)",
                        (f"item{i:02d}", item["name"], item["unit"], item["price"],
                         int(item["in_stock"]), json.dumps(item["aliases"], ensure_ascii=False)))


# --- catalog ---------------------------------------------------------------

def _item(row):
    return {"id": row["id"], "name": row["name"], "unit": row["unit"], "price": row["price"],
            "in_stock": bool(row["in_stock"]), "aliases": json.loads(row["aliases"])}


def list_catalog():
    with connect() as con:
        return [_item(r) for r in con.execute("SELECT * FROM catalog_items ORDER BY name")]


def save_catalog_item(data, item_id=None):
    item_id = item_id or "item" + uuid.uuid4().hex[:6]
    aliases = [a.strip() for a in data.get("aliases", []) if a.strip()]
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO catalog_items VALUES (?,?,?,?,?,?)",
                    (item_id, data["name"].strip(), data["unit"], float(data["price"]),
                     int(bool(data.get("in_stock", True))), json.dumps(aliases, ensure_ascii=False)))
    return item_id


def delete_catalog_item(item_id):
    with connect() as con:
        con.execute("DELETE FROM catalog_items WHERE id=?", (item_id,))


# --- orders ----------------------------------------------------------------

def _order(row):
    d = dict(row)
    d["items"] = json.loads(d["items"])
    d["needs_check"] = bool(d["needs_check"])
    return d


def insert_order(order):
    order = dict(order)
    order.setdefault("id", "ord_" + uuid.uuid4().hex[:8])
    order.setdefault("created_at", time.time())
    with connect() as con:
        con.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (order["id"], order["customer_name"], order.get("language"), order.get("transcript"),
                     order.get("audio_reference"), json.dumps(order["items"], ensure_ascii=False),
                     order["total"], order.get("delivery_time"), order["status"],
                     int(order.get("needs_check", False)), order["created_at"]))
    return get_order(order["id"])


def update_order(order_id, **fields):
    if "items" in fields:
        fields["items"] = json.dumps(fields["items"], ensure_ascii=False)
    if "needs_check" in fields:
        fields["needs_check"] = int(fields["needs_check"])
    cols = ", ".join(f"{k}=?" for k in fields)
    with connect() as con:
        con.execute(f"UPDATE orders SET {cols} WHERE id=?", (*fields.values(), order_id))
    return get_order(order_id)


def get_order(order_id):
    with connect() as con:
        row = con.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    return _order(row) if row else None


def list_orders():
    with connect() as con:
        return [_order(r) for r in con.execute("SELECT * FROM orders ORDER BY created_at DESC")]


def clear_orders():
    with connect() as con:
        con.execute("DELETE FROM orders")
