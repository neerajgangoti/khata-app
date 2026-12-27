from datetime import date

import pytest

from khata.exporters import CsvExporter, JsonExporter
from khata.formatting import inr, inr_short
from khata.importer import read_csv
from khata.models import Expense, InvalidEntry, Month, parse_rupees
from khata.reports import month_report, monthly_totals, nice_ceiling
from khata.tools import retry


@pytest.mark.parametrize("text, paise", [("250", 25000), ("₹1,250.50", 125050), (" 0.01 ", 1)])
def test_reads_rupees(text, paise):
    assert parse_rupees(text) == paise


@pytest.mark.parametrize("text", ["", "abc", "-5", "0", "1.234", "NaN", "Infinity", "10000001"])
def test_rejects_bad_amounts(text):
    with pytest.raises(InvalidEntry):
        parse_rupees(text)


@pytest.mark.parametrize("paise, shown", [
    (0, "₹0.00"), (99900, "₹999.00"), (100000, "₹1,000.00"),
    (123456789, "₹12,34,567.89"), (-5050, "-₹50.50"),
])
def test_indian_grouping(paise, shown):
    assert inr(paise) == shown


def test_short_money():
    assert inr_short(12345600) == "₹1,23,456"


def test_months_cross_years():
    assert Month(2026, 1).shift(-1) == Month(2025, 12)
    assert Month(2026, 12).shift(1) == Month(2027, 1)
    assert Month(2028, 2).last == date(2028, 2, 29)


def test_month_report():
    expenses = [
        Expense(date(2026, 12, 1), "Rice", "Food", 60000),
        Expense(date(2026, 12, 1), "Bus", "Travel", 5000),
        Expense(date(2026, 12, 3), "Dal", "Food", 50000),
    ]
    report = month_report(Month(2026, 12), expenses, {"Food": 100000, "Fun": 50000}, date(2026, 12, 22))
    assert report.spent == 115000
    assert report.by_day[:3] == [65000, 0, 50000]
    assert report.days_left == 10
    assert report.per_day == 3500
    food = report.by_category[0]
    assert (food.name, food.percent, food.over_by) == ("Food", 110, 10000)


def test_monthly_totals_keep_empty_months():
    one = [Expense(date(2026, 11, 5), "Rice", "Food", 100)]
    assert [t for _, t in monthly_totals(one, Month(2026, 12), 3)] == [0, 100, 0]


@pytest.mark.parametrize("value, top", [(0, 10000), (431000, 500000), (100000, 100000), (150000, 150000), (2084800, 2500000)])
def test_chart_top(value, top):
    assert nice_ceiling(value) == top


def test_import_keeps_good_rows_and_explains_bad_ones():
    rows = list(read_csv(b"Date,Item,Category,Amount\n2026-12-01,Tea,food,20\n2026-12-01,Tea,food,abc\n"))
    assert rows[0] == (2, Expense(date(2026, 12, 1), "Tea", "Food", 2000))
    assert rows[1][0] == 3 and "number" in str(rows[1][1])


def test_import_needs_headings():
    with pytest.raises(InvalidEntry, match="amount"):
        list(read_csv(b"date,item,category\n"))


def test_exports_can_be_imported_again():
    book = [Expense(date(2026, 12, 1), 'Tea, "special"', "Food", 2050)]
    text = "".join(CsvExporter().lines(book))
    assert [e for _, e in read_csv(text.encode())] == book


def test_csv_export_blocks_formulas():
    text = "".join(CsvExporter().lines([Expense(date(2026, 12, 1), "=1+1", "Food", 100)]))
    assert "'=1+1" in text


def test_json_export_is_valid():
    import json
    book = [Expense(date(2026, 12, d), "Tea", "Food", 100) for d in (1, 2)]
    assert len(json.loads("".join(JsonExporter().lines(book)))) == 2


def test_retry_gives_up_after_the_limit():
    calls = []

    @retry(times=3, on=OSError, wait=0)
    def broken():
        calls.append(1)
        raise OSError

    with pytest.raises(OSError):
        broken()
    assert len(calls) == 3
