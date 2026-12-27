"""Use your book from a terminal.

    python cli.py asha add "Masala chai" 20 Food
    python cli.py asha report
"""
import argparse
import sys
from datetime import date

from khata import create_app
from khata.book import Book
from khata.formatting import inr
from khata.models import Expense, InvalidEntry, Month
from khata.reports import month_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Khata in your terminal")
    parser.add_argument("username", help="an account you created on the website")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add an expense")
    add.add_argument("item")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("--date", default=date.today().isoformat())
    commands.add_parser("report", help="show this month")
    return parser


def main(arguments: list[str] | None = None, app=None) -> int:
    args = build_parser().parse_args(arguments)
    app = app or create_app()
    with app.extensions["database"].transaction() as conn:
        user = conn.execute("SELECT id FROM users WHERE username = ?", (args.username,)).fetchone()
        if user is None:
            print(f"No account called {args.username}. Create it on the website first.")
            return 1
        book = Book(conn, user["id"])
        match args.command:
            case "add":
                try:
                    expense = Expense.from_text(args.date, args.item, args.category, args.amount)
                except InvalidEntry as error:
                    print(error)
                    return 1
                book.add(expense)
                print(f"Added {expense.item}, {inr(expense.paise)}")
            case "report":
                month = Month.of(date.today())
                report = month_report(month, book.in_month(month), book.budgets(), date.today())
                print(f"{month.name} {month.year}")
                for line in report.by_category:
                    print(f"{line.name:<10}{inr(line.spent):>16}")
                print(f"{'Total':<10}{inr(report.spent):>16}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
