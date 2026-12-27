"""Book is the only place that runs SQL on expenses and budgets.

It is created for one user, and every query includes that user's id, so one
person can never read or change another person's entries.
"""
import sqlite3
from collections.abc import Iterable
from datetime import date

from .models import Expense, Month


class Book:
    def __init__(self, conn: sqlite3.Connection, user_id: int):
        self._conn = conn
        self._user_id = user_id

    @staticmethod
    def _to_expense(row: sqlite3.Row) -> Expense:
        return Expense(
            date.fromisoformat(row["spent_on"]),
            row["item"], row["category"], row["paise"], row["id"],
        )

    def add(self, expense: Expense) -> int:
        return self._conn.execute(
            "INSERT INTO expenses (user_id, spent_on, item, category, paise) "
            "VALUES (?, ?, ?, ?, ?)",
            (self._user_id, expense.spent_on.isoformat(), expense.item,
             expense.category, expense.paise),
        ).lastrowid

    def add_many(self, expenses: Iterable[Expense]) -> int:
        return sum(1 for expense in expenses if self.add(expense))

    def get(self, expense_id: int) -> Expense | None:
        row = self._conn.execute(
            "SELECT * FROM expenses WHERE id = ? AND user_id = ? AND deleted = 0",
            (expense_id, self._user_id),
        ).fetchone()
        return self._to_expense(row) if row else None

    def update(self, expense_id: int, expense: Expense) -> bool:
        return self._conn.execute(
            "UPDATE expenses SET spent_on = ?, item = ?, category = ?, paise = ? "
            "WHERE id = ? AND user_id = ? AND deleted = 0",
            (expense.spent_on.isoformat(), expense.item, expense.category,
             expense.paise, expense_id, self._user_id),
        ).rowcount == 1

    def set_deleted(self, expense_id: int, deleted: bool) -> bool:
        return self._conn.execute(
            "UPDATE expenses SET deleted = ? WHERE id = ? AND user_id = ?",
            (int(deleted), expense_id, self._user_id),
        ).rowcount == 1

    def find(self, first: date, last: date, words: str = "", category: str = "") -> list[Expense]:
        """Newest first. Empty filters match everything."""
        sql = "SELECT * FROM expenses WHERE user_id = ? AND deleted = 0 AND spent_on BETWEEN ? AND ?"
        values: list = [self._user_id, first.isoformat(), last.isoformat()]
        if words:
            sql += " AND instr(lower(item), lower(?)) > 0"
            values.append(words)
        if category:
            sql += " AND category = ?"
            values.append(category)
        rows = self._conn.execute(sql + " ORDER BY spent_on DESC, id DESC", values)
        return [self._to_expense(row) for row in rows]

    def in_month(self, month: Month, words: str = "", category: str = "") -> list[Expense]:
        return self.find(month.first, month.last, words, category)

    def everything(self) -> list[Expense]:
        return self.find(date.min, date.max)

    def budgets(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT category, paise FROM budgets WHERE user_id = ?", (self._user_id,)
        )
        return {row["category"]: row["paise"] for row in rows}

    def set_budgets(self, budgets: dict[str, int]) -> None:
        self._conn.execute("DELETE FROM budgets WHERE user_id = ?", (self._user_id,))
        self._conn.executemany(
            "INSERT INTO budgets (user_id, category, paise) VALUES (?, ?, ?)",
            [(self._user_id, category, paise) for category, paise in budgets.items()],
        )
