"""Data models for the expense tracker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Expense:
    """One expense record.

    `frozen=True` makes instances immutable, so an Expense can't be changed
    by accident after it is created.
    """

    amount: float
    category: str
    description: str
    spent_on: date
    id: int | None = None  # None until the database assigns an id

    def __post_init__(self) -> None:
        # Validation lives on the model, so every way of creating an Expense
        # (CLI, tests, a future web UI) follows the same rules.
        if self.amount <= 0:
            raise ValueError("amount must be greater than zero")
        if not self.category.strip():
            raise ValueError("category cannot be empty")
