# store.py: load the CSVs into SQLite and answer the support team's questions.
# SQLite comes with Python. Indexes on phone and AWB make lookups fast (see README, 1 lakh orders).
import csv, os, re, sqlite3
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
STUCK_AFTER_DAYS = 7

SCHEMA = """
CREATE TABLE orders (order_id TEXT PRIMARY KEY, customer_phone TEXT, customer_name TEXT,
    created_at TEXT, status TEXT, courier TEXT, awb TEXT, pincode TEXT, items TEXT,
    total INTEGER, shipped_at TEXT);
CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY, customer_phone TEXT, created_at TEXT,
    channel TEXT, message TEXT, status TEXT);
CREATE INDEX idx_orders_phone ON orders(customer_phone, created_at);
CREATE INDEX idx_orders_awb ON orders(awb);
CREATE INDEX idx_tickets_phone ON tickets(customer_phone);
"""


def load(data_dir=f"{HERE}/data", db_path=":memory:"):
    """Build a fresh database from orders.csv and tickets.csv. Returns the connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row           # rows behave like dicts: row["status"]
    conn.executescript(SCHEMA)
    with open(f"{data_dir}/orders.csv", encoding="utf-8") as f:
        conn.executemany("INSERT INTO orders VALUES (:order_id, :customer_phone, :customer_name, "
                         ":created_at, :status, :courier, :awb, :pincode, :items, :total, :shipped_at)",
                         ({**r, "shipped_at": r.get("shipped_at", "")} for r in csv.DictReader(f)))
    with open(f"{data_dir}/tickets.csv", encoding="utf-8") as f:
        conn.executemany("INSERT INTO tickets VALUES (:ticket_id, :customer_phone, :created_at, "
                         ":channel, :message, :status)", csv.DictReader(f))
    conn.commit()
    return conn


def clean_phone(text):
    """'+91 98765 00011' or '098765-00011' -> '9876500011'."""
    digits = re.sub(r"\D", "", text)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def search(conn, query):
    """Look up by phone, order ID or AWB. Returns (how_found, orders newest first) of that customer."""
    query = query.strip()
    if not query:
        return None, []        # otherwise "" would match the empty AWB of packed orders
    phone = clean_phone(query)
    if len(phone) == 10 and conn.execute("SELECT 1 FROM orders WHERE customer_phone=?", (phone,)).fetchone():
        how = "phone"
    else:
        row = conn.execute("SELECT customer_phone FROM orders WHERE order_id=? OR awb=?",
                           (query.upper(), query.upper())).fetchone()
        if not row:
            return None, []
        phone, how = row["customer_phone"], "order ID / AWB"
    orders = conn.execute("SELECT * FROM orders WHERE customer_phone=? ORDER BY created_at DESC",
                          (phone,)).fetchall()
    return how, orders


def latest_order(conn, phone, before="9999"):
    """The customer's newest order placed before `before` (a ticket's time), so a ticket is
    matched with the order the customer was actually asking about, not one placed later."""
    return conn.execute("SELECT * FROM orders WHERE customer_phone=? AND created_at<=? "
                        "ORDER BY created_at DESC LIMIT 1", (phone, before)).fetchone()


def open_tickets(conn):
    return conn.execute("SELECT * FROM tickets WHERE status='open' ORDER BY created_at").fetchall()


def snapshot_time(conn):
    """The newest timestamp in the data. The data is a fixed snapshot, so 'today' = this moment.
    With live data you would pass datetime.now() instead."""
    row = conn.execute("SELECT max(t) FROM (SELECT max(created_at) t FROM orders "
                       "UNION SELECT max(created_at) FROM tickets)").fetchone()
    return datetime.fromisoformat(row[0])


def is_stuck(order, as_of):
    """Shipped more than 7 days ago and still not delivered.
    If shipped_at is missing (the 4 sample rows), use created_at: it can only be earlier,
    so we may flag a bit early, never late. Better for support than missing one."""
    if order["status"] != "shipped":
        return False
    shipped = datetime.fromisoformat(order["shipped_at"] or order["created_at"])
    return as_of - shipped > timedelta(days=STUCK_AFTER_DAYS)


def flags(conn, as_of=None):
    """Returns (stuck_orders, customers_with_several_open_tickets)."""
    as_of = as_of or snapshot_time(conn)
    shipped = conn.execute("SELECT * FROM orders WHERE status='shipped' ORDER BY created_at").fetchall()
    stuck = [o for o in shipped if is_stuck(o, as_of)]
    chasing = conn.execute("""SELECT customer_phone, count(*) AS open_tickets FROM tickets
                              WHERE status='open' GROUP BY customer_phone HAVING count(*) > 1
                              ORDER BY open_tickets DESC, customer_phone""").fetchall()
    return stuck, chasing
