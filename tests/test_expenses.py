from datetime import date

import pytest

from expense_tracker.cli import main
from expense_tracker.models import Expense
from expense_tracker.storage import ExpenseStore


@pytest.fixture
def store():
    # ":memory:" is a throwaway database that lives only in RAM, so tests
    # are fast and never touch your real data.
    s = ExpenseStore(":memory:")
    yield s
    s.close()


def test_rejects_non_positive_amount():
    with pytest.raises(ValueError):
        Expense(0, "food", "", date.today())


def test_rejects_blank_category():
    with pytest.raises(ValueError):
        Expense(5, "   ", "", date.today())


def test_add_assigns_id_and_normalises_category(store):
    saved = store.add(Expense(12.5, "  Food ", "lunch", date(2026, 12, 1)))
    assert saved.id == 1
    assert saved.category == "food"


def test_list_filters_by_month_and_category(store):
    store.add(Expense(10, "food", "", date(2026, 11, 30)))
    store.add(Expense(20, "food", "", date(2026, 12, 1)))
    store.add(Expense(30, "rent", "", date(2026, 12, 2)))

    assert [e.amount for e in store.list(month="2026-12")] == [30, 20]  # newest first
    assert [e.amount for e in store.list(category="food")] == [20, 10]


def test_totals_by_category(store):
    store.add(Expense(10, "food", "", date(2026, 12, 1)))
    store.add(Expense(5.25, "food", "", date(2026, 12, 2)))
    store.add(Expense(100, "rent", "", date(2026, 12, 3)))
    assert store.totals_by_category() == {"rent": 100, "food": 15.25}


def test_delete(store):
    saved = store.add(Expense(10, "food", "", date.today()))
    assert store.delete(saved.id) is True
    assert store.delete(saved.id) is False


def test_export_csv(store, tmp_path):
    store.add(Expense(10, "food", "pizza", date(2026, 12, 1)))
    out = tmp_path / "out.csv"
    assert store.export_csv(out) == 1
    assert "pizza" in out.read_text()


def test_cli_end_to_end(tmp_path, capsys):
    db = str(tmp_path / "e.db")
    assert main(["--db", db, "add", "9.99", "Books", "-d", "Python book", "--date", "2026-12-16"]) == 0
    assert main(["--db", db, "summary"]) == 0
    output = capsys.readouterr().out
    assert "books" in output
    assert "9.99" in output


def test_cli_reports_bad_amount(tmp_path, capsys):
    assert main(["--db", str(tmp_path / "e.db"), "add", "-5", "food"]) == 1
    assert "greater than zero" in capsys.readouterr().err
