"""SQLite storage layer.

All SQL lives in this file. The rest of the app talks to `ExpenseStore`
and never writes SQL itself. That separation is called the *repository
pattern*: swap this file for a Postgres version and nothing else changes.
"""

from __future__ import annotations

import csv
import sqlite3
from datetime import date
from pathlib import Path

from .models import Expense

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    amount      REAL    NOT NULL CHECK (amount > 0),
    category    TEXT    NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    spent_on    TEXT    NOT NULL           -- ISO date, e.g. 2026-12-16
);
CREATE INDEX IF NOT EXISTS idx_expenses_spent_on ON expenses (spent_on);
"""


class ExpenseStore:
    """Reads and writes expenses in a SQLite database file."""

    def __init__(self, db_path: str | Path = "expenses.db") -> None:
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path)
        # The row factory lets us read columns by name: row["amount"]
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)

    # --- context manager support: `with ExpenseStore() as store:` ---
    def __enter__(self) -> "ExpenseStore":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    # --- CRUD -------------------------------------------------------------
    def add(self, expense: Expense) -> Expense:
        category = expense.category.strip().lower()
        # The `?` placeholders stop SQL injection: values are never pasted
        # into the SQL string.
        with self._conn:  # commits on success, rolls back on error
            cur = self._conn.execute(
                "INSERT INTO expenses (amount, category, description, spent_on) "
                "VALUES (?, ?, ?, ?)",
                (expense.amount, category, expense.description, expense.spent_on.isoformat()),
            )
        return Expense(expense.amount, category, expense.description, expense.spent_on, id=cur.lastrowid)

    def list(self, month: str | None = None, category: str | None = None) -> list[Expense]:
        """Return expenses, newest first, optionally filtered.

        month: "YYYY-MM", e.g. "2026-12"
        """
        sql = "SELECT * FROM expenses WHERE 1=1"
        params: list[str] = []
        if month:
            sql += " AND substr(spent_on, 1, 7) = ?"
            params.append(month)
        if category:
            sql += " AND category = ?"
            params.append(category.strip().lower())
        sql += " ORDER BY spent_on DESC, id DESC"
        return [self._row_to_expense(r) for r in self._conn.execute(sql, params)]

    def delete(self, expense_id: int) -> bool:
        with self._conn:
            cur = self._conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        return cur.rowcount > 0

    # --- reporting --------------------------------------------------------
    def totals_by_category(self, month: str | None = None) -> dict[str, float]:
        sql = "SELECT category, SUM(amount) AS total FROM expenses"
        params: list[str] = []
        if month:
            sql += " WHERE substr(spent_on, 1, 7) = ?"
            params.append(month)
        sql += " GROUP BY category ORDER BY total DESC"
        return {r["category"]: round(r["total"], 2) for r in self._conn.execute(sql, params)}

    def export_csv(self, path: str | Path, month: str | None = None) -> int:
        expenses = self.list(month=month)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "date", "category", "amount", "description"])
            for e in expenses:
                writer.writerow([e.id, e.spent_on.isoformat(), e.category, f"{e.amount:.2f}", e.description])
        return len(expenses)

    @staticmethod
    def _row_to_expense(row: sqlite3.Row) -> Expense:
        return Expense(
            id=row["id"],
            amount=row["amount"],
            category=row["category"],
            description=row["description"],
            spent_on=date.fromisoformat(row["spent_on"]),
        )
