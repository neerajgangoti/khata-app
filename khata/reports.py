"""Pure calculations: no database, no web. That makes them easy to test."""
import math
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from .models import CATEGORIES, Expense, Month


@dataclass(frozen=True)
class CategoryLine:
    name: str
    spent: int
    budget: int | None

    @property
    def percent(self) -> int:
        return round(100 * self.spent / self.budget) if self.budget else 0

    @property
    def over_by(self) -> int:
        return max(0, self.spent - self.budget) if self.budget else 0


@dataclass(frozen=True)
class MonthReport:
    month: Month
    spent: int
    budget: int
    days_left: int
    by_day: list[int]
    by_category: list[CategoryLine]

    @property
    def left(self) -> int:
        return self.budget - self.spent

    @property
    def per_day(self) -> int:
        """What can still be spent each day without passing the budget."""
        return max(0, self.left) // self.days_left if self.days_left else 0


def totals_by(expenses: Iterable[Expense], key) -> Counter:
    """Add up paise for each value that `key` returns."""
    totals = Counter()
    for expense in expenses:
        totals[key(expense)] += expense.paise
    return totals


def month_report(month: Month, expenses: list[Expense], budgets: dict[str, int], today: date) -> MonthReport:
    days = totals_by(expenses, lambda e: e.spent_on.day)
    categories = totals_by(expenses, lambda e: e.category)

    if month == Month.of(today):
        days_left = month.length - today.day + 1  # today still counts
    else:
        days_left = month.length if month > Month.of(today) else 0

    lines = [
        CategoryLine(name, categories[name], budgets.get(name))
        for name in CATEGORIES
        if categories[name] or name in budgets
    ]
    return MonthReport(
        month=month,
        spent=sum(categories.values()),
        budget=sum(budgets.values()),
        days_left=days_left,
        by_day=[days[day] for day in range(1, month.length + 1)],
        by_category=sorted(lines, key=lambda line: line.spent, reverse=True),
    )


def monthly_totals(expenses: Iterable[Expense], last: Month, count: int = 12) -> list[tuple[Month, int]]:
    totals = totals_by(expenses, lambda e: Month.of(e.spent_on))
    months = [last.shift(-back) for back in reversed(range(count))]
    return [(month, totals[month]) for month in months]


def nice_ceiling(value: int) -> int:
    """Round a chart's top up to a friendly number of rupees: 4,310 becomes 5,000."""
    if value <= 0:
        return 100_00
    step = 10 ** math.floor(math.log10(value))
    return next(int(step * m) for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if step * m >= value)
