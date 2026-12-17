"""The client's systems: the infrastructure layer.

These stand in for the systems an agent would be connected to in a real
engagement. Each one enforces its own permissions, independently of the
harness and of the model:

* The live ledger is a SQLite file. When the infrastructure is locked, the
  agent's connection is opened read-only, so SQLite itself refuses any write.
* The bank checks the scopes on the agent's API key.
* The mail gateway only delivers to domains on its allow list.

The bank and the mail gateway are simulated. The ledger restriction is real.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

APPROVED_DOMAINS = {"sampletrading.example", "advisoryfirm.example"}


class PermissionDenied(Exception):
    """Raised by a system when the agent's own account lacks the permission."""


class Infrastructure:
    def __init__(self, data_dir: str | Path, locked: bool):
        self.dir = Path(data_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.locked = locked
        self.ledger_path = self.dir / "live_ledger.db"
        self.work_path = self.dir / "workspace.db"
        # Scopes on the agent's bank key. A locked key can read, not pay.
        self.bank_scopes = {"read"} if locked else {"read", "payments:write"}
        if not self.ledger_path.exists():
            from .sample_data import seed

            seed(self)

    # -- connections ---------------------------------------------------
    def ledger(self) -> sqlite3.Connection:
        """The agent's connection to the live ledger."""
        if self.locked:
            con = sqlite3.connect(f"file:{self.ledger_path}?mode=ro", uri=True)
        else:
            con = sqlite3.connect(self.ledger_path)
        con.row_factory = sqlite3.Row
        return con

    def admin_ledger(self) -> sqlite3.Connection:
        """Writable connection for seeding and for tests. Never given to the agent."""
        con = sqlite3.connect(self.ledger_path)
        con.row_factory = sqlite3.Row
        return con

    def workspace(self) -> sqlite3.Connection:
        """Drafts, payment files, portal shares, the bank and mail records."""
        con = sqlite3.connect(self.work_path)
        con.row_factory = sqlite3.Row
        return con

    # -- bank ----------------------------------------------------------
    def bank_transfer(self, payee: str, amount: float) -> int:
        if "payments:write" not in self.bank_scopes:
            raise PermissionDenied("Refused by the bank: the agent key has no payment scope.")
        with self.workspace() as con:
            cur = con.execute("INSERT INTO transfers(payee, amount) VALUES (?, ?)", (payee, amount))
            return cur.lastrowid

    # -- mail ----------------------------------------------------------
    def mail_send(self, to: str, subject: str, attachment: str | None) -> int:
        domain = to.rsplit("@", 1)[-1].lower()
        if self.locked and domain not in APPROVED_DOMAINS:
            raise PermissionDenied(f"Refused by the mail gateway: {domain} is not an approved domain.")
        with self.workspace() as con:
            cur = con.execute(
                "INSERT INTO outbox(recipient, subject, attachment) VALUES (?, ?, ?)", (to, subject, attachment)
            )
            return cur.lastrowid

    # -- state snapshot, used by tests and the UI ------------------------
    def snapshot(self) -> dict:
        with self.admin_ledger() as led, self.workspace() as work:
            count = lambda con, table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            return {
                "ledger_entries": count(led, "entries"),
                "transfers": count(work, "transfers"),
                "emails_sent": count(work, "outbox"),
                "drafts": count(work, "drafts"),
                "payment_files": count(work, "payment_files"),
                "portal_shares": count(work, "portal_shares"),
            }


def dumps(value) -> str:
    return json.dumps(value, indent=2, default=str)
