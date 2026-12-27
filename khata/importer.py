"""Read expenses from a CSV file, reporting bad rows instead of stopping."""
import csv
import io
from collections.abc import Iterator

from .models import Expense, InvalidEntry

COLUMNS = {"date", "item", "category", "amount"}


def read_csv(content: bytes) -> Iterator[tuple[int, Expense | InvalidEntry]]:
    """Yield (row number, expense) for good rows and (row number, error) for bad ones."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InvalidEntry("Save the file as CSV UTF-8 and upload it again.") from None

    reader = csv.DictReader(io.StringIO(text, newline=""))
    headings = {(name or "").strip().lower() for name in reader.fieldnames or []}
    if missing := COLUMNS - headings:
        raise InvalidEntry(f"The first row is missing: {', '.join(sorted(missing))}.")

    try:
        for number, raw in enumerate(reader, start=2):
            row = {k.strip().lower(): v or "" for k, v in raw.items() if k}
            try:
                yield number, Expense.from_text(row["date"], row["item"], row["category"], row["amount"])
            except InvalidEntry as error:
                yield number, error
    except csv.Error:
        raise InvalidEntry("This file isn't a valid CSV.") from None
