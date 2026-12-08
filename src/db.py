
"""The Database container of the print shop: one SQLite file.

The tables are the ERD of docs/2-structure:
same names, same keys, same rules.
"""

import sqlite3


SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS operators (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS paper_formats (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    price_per_page  REAL NOT NULL,
    sheets_in_stock INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS print_orders (
    id          INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    operator_id INTEGER REFERENCES operators (id),
    created_at  TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (
        status IN (
            'Submitted',
            'Paid',
            'Printing',
            'Ready',
            'Collected',
            'Cancelled'
        )
    )
);

CREATE TABLE IF NOT EXISTS print_items (
    id              INTEGER PRIMARY KEY,
    print_order_id  INTEGER NOT NULL REFERENCES print_orders (id),
    paper_format_id INTEGER NOT NULL REFERENCES paper_formats (id),
    file_name       TEXT NOT NULL,
    page_count      INTEGER NOT NULL CHECK (page_count >= 1),
    copies          INTEGER NOT NULL CHECK (copies >= 1),
    is_color        INTEGER NOT NULL CHECK (is_color IN (0, 1)),
    is_double_sided INTEGER NOT NULL CHECK (is_double_sided IN (0, 1))
);

CREATE TABLE IF NOT EXISTS payments (
    id                 INTEGER PRIMARY KEY,
    print_order_id     INTEGER NOT NULL UNIQUE REFERENCES print_orders (id),
    amount             REAL NOT NULL,
    paid_at            TEXT NOT NULL,
    transaction_number TEXT NOT NULL,
    refunded_at        TEXT
);
"""


DEMO_DATA = """
INSERT INTO customers (id, name, email) VALUES
    (1, 'Olha Marchenko', 'olha.marchenko@student.uni.example'),
    (2, 'Pavlo Sydorenko', 'pavlo.sydorenko@student.uni.example');

INSERT INTO operators (id, name) VALUES
    (1, 'Iryna Savchuk');

INSERT INTO paper_formats (id, name, price_per_page, sheets_in_stock) VALUES
    (1, 'A4', 1.50, 1000),
    (2, 'A3', 3.00, 10);
"""


def connect(path="print_shop.db", demo_data=False):
    """Open the database, create missing tables and optionally add demo data."""

    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row

    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)

    if (
        demo_data
        and db.execute(
            "SELECT COUNT(*) FROM paper_formats"
        ).fetchone()[0] == 0
    ):
        db.executescript(DEMO_DATA)

    return db
