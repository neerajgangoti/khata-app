"""One job, several formats. Each exporter fills in the same two blanks."""
import csv
import io
import json
from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator

from .models import Expense


class Exporter(ABC):
    mimetype: str

    @abstractmethod
    def lines(self, expenses: Iterable[Expense]) -> Iterator[str]:
        """Yield the file piece by piece, so a big book never fills memory."""


class CsvExporter(Exporter):
    mimetype = "text/csv"

    def lines(self, expenses):
        yield self._row(["date", "item", "category", "amount"])
        for e in expenses:
            yield self._row([e.spent_on, self._safe(e.item), e.category, f"{e.paise / 100:.2f}"])

    @staticmethod
    def _row(values) -> str:
        buffer = io.StringIO()
        csv.writer(buffer).writerow(values)
        return buffer.getvalue()

    @staticmethod
    def _safe(text: str) -> str:
        """Stop spreadsheets from running an item such as '=1+1' as a formula."""
        return "'" + text if text.startswith(("=", "+", "-", "@")) else text


class JsonExporter(Exporter):
    mimetype = "application/json"

    def lines(self, expenses):
        yield "[\n"
        for number, e in enumerate(expenses):
            record = {"date": e.spent_on.isoformat(), "item": e.item,
                      "category": e.category, "amount": f"{e.paise / 100:.2f}"}
            yield (",\n" if number else "") + json.dumps(record, ensure_ascii=False)
        yield "\n]\n"


EXPORTERS: dict[str, Exporter] = {"csv": CsvExporter(), "json": JsonExporter()}
