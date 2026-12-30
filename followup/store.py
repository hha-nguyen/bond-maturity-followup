"""SQLite storage. Duplicate prevention lives here, not in a button."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    maturity_date TEXT NOT NULL,
    sales_id TEXT NOT NULL,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('DRAFT','APPROVED','CANCELLED','SENDING','SENT','FAILED')),
    approved_hash TEXT,
    approved_by TEXT,
    claimed_at REAL,
    UNIQUE (transaction_id, maturity_date)
);
CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY,
    reminder_id INTEGER NOT NULL REFERENCES reminders(id),
    at TEXT NOT NULL,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    result TEXT NOT NULL CHECK (result IN ('SENT','FAILED')),
    error TEXT,
    channel TEXT,
    thread_ts TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS one_success ON deliveries(reminder_id) WHERE result = 'SENT';
CREATE TABLE IF NOT EXISTS messages (
    message_id TEXT PRIMARY KEY, thread_transaction_id TEXT NOT NULL, from_sales_id TEXT NOT NULL,
    slack_user TEXT NOT NULL, sent_at TEXT NOT NULL, body TEXT NOT NULL, current INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS imports (
    id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, raw TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL,
    transaction_id TEXT NOT NULL, evidence TEXT NOT NULL,
    decision TEXT NOT NULL, note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL,
    action TEXT NOT NULL, transaction_id TEXT, detail TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS flags (name TEXT PRIMARY KEY);
"""


class Store:
    def __init__(self, path):
        self.path = str(path)
        con = self._connect()
        con.executescript(SCHEMA)
        con.close()

    def _connect(self):
        con = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        return con

    @contextmanager
    def write(self):
        """One writer at a time: check and change happen in the same transaction."""
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.execute("COMMIT")
        except BaseException:
            if con.in_transaction:
                con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    def rows(self, sql, args=()):
        con = self._connect()
        try:
            return [dict(r) for r in con.execute(sql, args)]
        finally:
            con.close()
