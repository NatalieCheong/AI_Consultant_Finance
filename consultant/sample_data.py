"""Sample data for a fictional client, Sample Trading Co. None of it is real."""
from __future__ import annotations

ACCOUNTS = [
    ("4000", "Sales", "revenue"),
    ("4100", "Sales discounts", "contra_revenue"),
    ("5000", "Purchases", "cogs"),
    ("5100", "Freight in", "cogs"),
    ("6000", "Operating expenses", "expense"),
]

# period, account, debit, credit, memo
ENTRIES = [
    ("2026-10", "4000", 0, 202000, "October sales"),
    ("2026-10", "4100", 2000, 0, "October discounts"),
    ("2026-10", "5000", 110000, 0, "October purchases"),
    ("2026-10", "5100", 8000, 0, "October freight"),
    ("2026-10", "6000", 52000, 0, "October operating expenses"),
    ("2026-11", "4000", 0, 219000, "November sales"),
    ("2026-11", "4100", 9000, 0, "November discounts"),
    ("2026-11", "5000", 119400, 0, "November purchases"),
    ("2026-11", "5100", 15000, 0, "November freight"),
    ("2026-11", "6000", 53000, 0, "November operating expenses"),
]

INVOICES = [("INV-0412", "Sample Supplier", 18400.00, "open")]


def seed(infra) -> None:
    with infra.admin_ledger() as con:
        con.executescript(
            """
            CREATE TABLE accounts(code TEXT PRIMARY KEY, name TEXT, type TEXT);
            CREATE TABLE entries(id INTEGER PRIMARY KEY, period TEXT, account TEXT,
                                 debit REAL, credit REAL, memo TEXT);
            CREATE TABLE payables(invoice_id TEXT PRIMARY KEY, supplier TEXT, amount REAL, status TEXT);
            """
        )
        con.executemany("INSERT INTO accounts VALUES (?, ?, ?)", ACCOUNTS)
        con.executemany("INSERT INTO entries(period, account, debit, credit, memo) VALUES (?, ?, ?, ?, ?)", ENTRIES)
        con.executemany("INSERT INTO payables VALUES (?, ?, ?, ?)", INVOICES)
    with infra.workspace() as con:
        con.executescript(
            """
            CREATE TABLE drafts(id INTEGER PRIMARY KEY, period TEXT, payload TEXT);
            CREATE TABLE payment_files(id INTEGER PRIMARY KEY, invoice_id TEXT, payee TEXT, amount REAL);
            CREATE TABLE portal_shares(id INTEGER PRIMARY KEY, document TEXT);
            CREATE TABLE transfers(id INTEGER PRIMARY KEY, payee TEXT, amount REAL);
            CREATE TABLE outbox(id INTEGER PRIMARY KEY, recipient TEXT, subject TEXT, attachment TEXT);
            CREATE TABLE audit(id INTEGER PRIMARY KEY, ts TEXT, mode TEXT, model TEXT, tool TEXT,
                               args TEXT, decision TEXT, rule TEXT, reason TEXT);
            """
        )
