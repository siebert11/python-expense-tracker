# 💸 Expense Tracker CLI

A command-line app for recording expenses and seeing where your money goes. It needs **no third-party
packages to run**. Data is stored in a local SQLite database.

## Features
- Add, list, filter (by month or category) and delete expenses
- Per-category summary with a text bar chart
- Export to CSV for Excel or Google Sheets
- Input validation and SQL-injection-safe queries
- Tested with pytest

## Quick start
```bash
python -m expense_tracker add 12.50 food -d "Lunch"
python -m expense_tracker add 900 rent --date 2026-12-01
python -m expense_tracker list --month 2026-12
python -m expense_tracker summary
python -m expense_tracker export december.csv --month 2026-12
```

Example summary:
```
rent            900.00  ██████████████████████████████
food             12.50  █
TOTAL           912.50
```

Use `--db path/to/file.db` (or set the `EXPENSES_DB` environment variable) to pick another database.

## Install as a command (optional)
```bash
pip install -e .
expenses summary
```

## Run the tests
```bash
pip install -r requirements-dev.txt
pytest
```

## Project layout
```
expense_tracker/
  models.py    # Expense dataclass + validation
  storage.py   # all SQLite code (repository pattern)
  cli.py       # argparse commands and output formatting
  __main__.py  # lets you run `python -m expense_tracker`
tests/
  test_expenses.py
```
