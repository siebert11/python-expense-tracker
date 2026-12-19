"""Command-line interface built with argparse (standard library, no installs)."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date

from .models import Expense
from .storage import ExpenseStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="expenses", description="Track your spending from the terminal.")
    parser.add_argument(
        "--db",
        default=os.environ.get("EXPENSES_DB", "expenses.db"),
        help="path to the SQLite file (default: %(default)s)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="record a new expense")
    add.add_argument("amount", type=float)
    add.add_argument("category")
    add.add_argument("-d", "--description", default="")
    add.add_argument("--date", type=date.fromisoformat, default=None, help="YYYY-MM-DD (default: today)")

    ls = sub.add_parser("list", help="show expenses")
    ls.add_argument("-m", "--month", help="YYYY-MM")
    ls.add_argument("-c", "--category")

    summary = sub.add_parser("summary", help="totals per category")
    summary.add_argument("-m", "--month", help="YYYY-MM")

    rm = sub.add_parser("delete", help="delete an expense by id")
    rm.add_argument("id", type=int)

    export = sub.add_parser("export", help="write expenses to a CSV file")
    export.add_argument("path")
    export.add_argument("-m", "--month", help="YYYY-MM")

    return parser


def bar(value: float, maximum: float, width: int = 30) -> str:
    """Draw a simple text bar, e.g. '██████'."""
    if maximum <= 0:
        return ""
    return "█" * max(1, round(value / maximum * width))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    with ExpenseStore(args.db) as store:
        if args.command == "add":
            try:
                expense = Expense(args.amount, args.category, args.description, args.date or date.today())
            except ValueError as err:
                print(f"error: {err}", file=sys.stderr)
                return 1
            saved = store.add(expense)
            print(f"Added #{saved.id}: {saved.amount:.2f} on {saved.category} ({saved.spent_on})")

        elif args.command == "list":
            rows = store.list(month=args.month, category=args.category)
            if not rows:
                print("No expenses found.")
                return 0
            print(f"{'ID':>4}  {'DATE':10}  {'CATEGORY':12}  {'AMOUNT':>9}  DESCRIPTION")
            for e in rows:
                print(f"{e.id:>4}  {e.spent_on}  {e.category:12}  {e.amount:>9.2f}  {e.description}")
            print(f"{'':>4}  {'':10}  {'TOTAL':12}  {sum(e.amount for e in rows):>9.2f}")

        elif args.command == "summary":
            totals = store.totals_by_category(month=args.month)
            if not totals:
                print("Nothing to summarise yet.")
                return 0
            top = max(totals.values())
            for cat, total in totals.items():
                print(f"{cat:12} {total:>9.2f}  {bar(total, top)}")
            print(f"{'TOTAL':12} {sum(totals.values()):>9.2f}")

        elif args.command == "delete":
            if not store.delete(args.id):
                print(f"No expense with id {args.id}", file=sys.stderr)
                return 1
            print(f"Deleted #{args.id}")

        elif args.command == "export":
            count = store.export_csv(args.path, month=args.month)
            print(f"Exported {count} expenses to {args.path}")

    return 0
