"""The things this app talks about: categories, months and expenses."""
import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

CATEGORIES = ("Food", "Travel", "Bills", "Shopping", "Health", "Fun", "Other")
MAX_PAISE = 1_00_00_000 * 100  # 1 crore rupees


class InvalidEntry(ValueError):
    """The user typed something we cannot save. The message tells them the fix."""


def parse_rupees(text: str) -> int:
    """Turn '1,250.50' into 125050 paise.

    Money is stored as whole paise because floats cannot hold 0.1 exactly.
    """
    cleaned = re.sub(r"[₹,\s]", "", text or "")
    try:
        paise = Decimal(cleaned) * 100
    except InvalidOperation:
        raise InvalidEntry("Enter the amount as a number, like 250 or 99.50.") from None
    if not paise.is_finite() or not 0 < paise <= MAX_PAISE:
        raise InvalidEntry("Enter an amount above ₹0 and up to ₹1 crore.")
    if paise != paise.to_integral_value():
        raise InvalidEntry("Use at most two digits after the decimal point.")
    return int(paise)


def parse_day(text: str) -> date:
    try:
        day = date.fromisoformat((text or "").strip())
    except ValueError:
        raise InvalidEntry("Enter the date as YYYY-MM-DD, like 2026-12-27.") from None
    if not 2000 <= day.year <= 2100:
        raise InvalidEntry("Enter a date between the years 2000 and 2100.")
    return day


@dataclass(frozen=True)
class Expense:
    spent_on: date
    item: str
    category: str
    paise: int
    id: int | None = None

    @classmethod
    def from_text(cls, spent_on: str, item: str, category: str, amount: str) -> "Expense":
        """Build an expense from form or CSV text, checking every field."""
        item = " ".join((item or "").split())
        if not 1 <= len(item) <= 80:
            raise InvalidEntry("Describe the expense in 1 to 80 characters.")
        category = (category or "").strip().title()
        if category not in CATEGORIES:
            raise InvalidEntry(f"Choose a category: {', '.join(CATEGORIES)}.")
        return cls(parse_day(spent_on), item, category, parse_rupees(amount))


@dataclass(frozen=True, order=True)
class Month:
    year: int
    number: int

    @classmethod
    def of(cls, day: date) -> "Month":
        return cls(day.year, day.month)

    @classmethod
    def from_text(cls, text: str) -> "Month":
        if not (match := re.fullmatch(r"(20\d\d)-(0[1-9]|1[0-2])", text or "")):
            raise InvalidEntry("Enter the month as YYYY-MM.")
        year, number = map(int, match.groups())
        return cls(year, number)

    def shift(self, months: int) -> "Month":
        year, index = divmod(self.year * 12 + self.number - 1 + months, 12)
        return Month(year, index + 1)

    @property
    def first(self) -> date:
        return date(self.year, self.number, 1)

    @property
    def last(self) -> date:
        return self.first + timedelta(days=self.length - 1)

    @property
    def length(self) -> int:
        return calendar.monthrange(self.year, self.number)[1]

    @property
    def name(self) -> str:
        return calendar.month_name[self.number]

    def __str__(self) -> str:
        return f"{self.year}-{self.number:02d}"
