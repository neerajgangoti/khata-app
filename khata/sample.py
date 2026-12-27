"""Invented entries for the demo book, so a visitor sees a working app at once."""
import random
from collections.abc import Iterator
from datetime import date, timedelta

from .models import Expense

BUDGETS = {"Food": 9000_00, "Travel": 3500_00, "Bills": 6000_00,
           "Shopping": 5000_00, "Health": 2000_00, "Fun": 2200_00}

# item, category, lowest and highest rupees, chance on any day
HABITS = [
    ("Vegetables", "Food", 120, 420, 0.38), ("Lunch at canteen", "Food", 80, 160, 0.45),
    ("Chai and samosa", "Food", 30, 70, 0.40), ("Metro card top-up", "Travel", 200, 300, 0.16),
    ("Auto to station", "Travel", 60, 140, 0.28), ("Medicines", "Health", 150, 600, 0.06),
    ("Movie tickets", "Fun", 350, 800, 0.07), ("Cricket turf booking", "Fun", 250, 400, 0.07),
    ("Kitchen supplies", "Shopping", 250, 900, 0.09), ("New shoes", "Shopping", 1400, 2600, 0.03),
    ("Birthday gift", "Other", 400, 1200, 0.03),
]
MONTHLY = {3: ("Electricity bill", 1450, 2600), 5: ("Broadband", 799, 799),
           8: ("Mobile recharge", 299, 299), 12: ("Gas cylinder", 850, 950)}


def sample_expenses(today: date, days: int = 400, seed: int = 7) -> Iterator[Expense]:
    dice = random.Random(seed)  # a fixed seed gives the same book every time
    for back in range(days, -1, -1):
        day = today - timedelta(days=back)
        if day.day in MONTHLY:
            item, low, high = MONTHLY[day.day]
            yield Expense(day, item, "Bills", dice.randint(low, high) * 100)
        for item, category, low, high, chance in HABITS:
            if dice.random() < chance:
                yield Expense(day, item, category, dice.randint(low, high) * 100)
