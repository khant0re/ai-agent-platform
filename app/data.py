"""Synthetic order data; no customer identities, external services or real payments."""
from datetime import date, timedelta
import random
import sqlite3
from contextlib import contextmanager

PRODUCTS = [
    ("Studio Headphones", "Audio", 39000),
    ("Pocket Speaker", "Audio", 24500),
    ("Mechanical Keyboard", "Accessories", 32000),
    ("USB-C Hub", "Accessories", 17500),
    ("Desk Lamp", "Home office", 21500),
    ("Monitor Stand", "Home office", 28000),
]

@contextmanager
def connect():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, ordered_at TEXT, product TEXT, category TEXT, region TEXT, quantity INTEGER, unit_price INTEGER, status TEXT)")
        rng = random.Random(42)
        for month in range(1, 7):
            for _ in range(84 + month * 16):
                product, category, price = rng.choice(PRODUCTS)
                day = date(2026, month, 1) + timedelta(days=rng.randrange(28))
                region = rng.choices(["Almaty", "Astana", "Shymkent", "Karaganda"], [40, 30, 18, 12])[0]
                db.execute("INSERT INTO orders (ordered_at,product,category,region,quantity,unit_price,status) VALUES (?,?,?,?,?,?,?)", (day.isoformat(), product, category, region, rng.randint(1, 3), price, rng.choices(["completed", "cancelled", "pending"], [88, 8, 4])[0]))
        db.commit()
        db.execute("PRAGMA query_only=ON")
        yield db
    finally:
        db.close()

def month_filter(month):
    if month is None:
        return "", []
    if month not in [f"2026-{i:02d}" for i in range(1, 7)]:
        raise ValueError("Month must be between 2026-01 and 2026-06.")
    return " AND substr(ordered_at,1,7)=?", [month]

def summary(month=None):
    filt, args = month_filter(month)
    with connect() as db:
        row = db.execute("SELECT count(*) AS orders, coalesce(sum(quantity),0) AS units, coalesce(sum(quantity*unit_price),0) AS revenue FROM orders WHERE status='completed'" + filt, args).fetchone()
        result = dict(row)
        result["average_order"] = round(result["revenue"] / result["orders"]) if result["orders"] else 0
        return {"period": month or "2026-01 to 2026-06", "currency": "KZT", **result}

def monthly():
    with connect() as db:
        rows = db.execute("SELECT substr(ordered_at,1,7) AS month, sum(quantity*unit_price) AS revenue, count(*) AS orders FROM orders WHERE status='completed' GROUP BY month ORDER BY month")
        return {"currency": "KZT", "rows": [dict(r) for r in rows]}

def ranking(group, month=None, limit=6):
    if group not in ("product", "region", "category"):
        raise ValueError("Invalid group")
    if not 1 <= limit <= 20:
        raise ValueError("Limit must be 1–20")
    filt, args = month_filter(month)
    with connect() as db:
        rows = db.execute(f"SELECT {group} AS name, sum(quantity*unit_price) AS revenue, count(*) AS orders, sum(quantity) AS units FROM orders WHERE status='completed'{filt} GROUP BY {group} ORDER BY revenue DESC, name LIMIT ?", [*args, limit])
        return {"period": month or "2026-01 to 2026-06", "currency": "KZT", "group": group, "rows": [dict(r) for r in rows]}
