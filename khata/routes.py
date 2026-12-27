"""The pages. Each one reads the request, asks a Book for data and shows it."""
from contextlib import contextmanager

import requests
from flask import (Blueprint, Response, abort, flash, g, jsonify, redirect,
                   render_template, request, url_for)

from .auth import database, login_required, today
from .book import Book
from .concepts import CONCEPTS
from .exporters import EXPORTERS
from .importer import read_csv
from .models import CATEGORIES, Expense, InvalidEntry, Month, parse_rupees
from .rates import rates_for
from .reports import month_report, monthly_totals, nice_ceiling

bp = Blueprint("main", __name__)


@contextmanager
def open_book():
    """The signed-in user's book, saved when the block ends."""
    with database().transaction() as conn:
        yield Book(conn, g.user["id"])


def month_or_404(text: str) -> Month:
    try:
        return Month.from_text(text)
    except InvalidEntry:
        abort(404)


def expense_from_form() -> Expense:
    form = request.form
    return Expense.from_text(form.get("spent_on"), form.get("item"),
                             form.get("category"), form.get("amount"))


@bp.get("/")
@login_required
def home():
    return redirect(url_for("main.month", text=Month.of(today())))


@bp.get("/month/<text>")
@login_required
def month(text, draft=None, status=200):
    chosen = month_or_404(text)
    words = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    with open_book() as book:
        report = month_report(chosen, book.in_month(chosen), book.budgets(), today())
        entries = book.in_month(chosen, words, category)
    default_day = today() if chosen == Month.of(today()) else chosen.first
    return render_template(
        "month.html", report=report, month=chosen, entries=entries, words=words,
        category=category, categories=CATEGORIES, top=nice_ceiling(max(report.by_day)),
        today=today(), default_day=default_day, draft=draft or {},
    ), status


@bp.post("/expenses")
@login_required
def add_expense():
    try:
        expense = expense_from_form()
    except InvalidEntry as error:
        flash(str(error), "error")
        shown = request.form.get("month") or str(Month.of(today()))
        return month(shown, draft=request.form, status=422)
    with open_book() as book:
        book.add(expense)
    flash(f"Added {expense.item}.", "done")
    return redirect(url_for("main.month", text=Month.of(expense.spent_on)))


@bp.route("/expenses/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    with open_book() as book:
        expense = book.get(expense_id) or abort(404)
        if request.method == "POST":
            try:
                changed = expense_from_form()
            except InvalidEntry as error:
                flash(str(error), "error")
                return render_template("edit.html", expense=expense, draft=request.form,
                                       categories=CATEGORIES), 422
            book.update(expense_id, changed)
            flash(f"Saved {changed.item}.", "done")
            return redirect(url_for("main.month", text=Month.of(changed.spent_on)))
    draft = {"item": expense.item, "category": expense.category,
             "spent_on": expense.spent_on, "amount": f"{expense.paise / 100:.2f}"}
    return render_template("edit.html", expense=expense, draft=draft, categories=CATEGORIES)


@bp.post("/expenses/<int:expense_id>/<any(delete, restore):action>")
@login_required
def delete_or_restore(expense_id, action):
    with open_book() as book:
        if not book.set_deleted(expense_id, action == "delete"):
            abort(404)
    if action == "delete":
        flash(str(expense_id), "undo")
    else:
        flash("Entry restored.", "done")
    return redirect(url_for("main.month", text=month_or_404(request.form.get("month"))))


@bp.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    if request.method == "POST":
        try:
            chosen = {name: parse_rupees(text) for name in CATEGORIES
                      if (text := request.form.get(name, "").strip())}
        except InvalidEntry as error:
            flash(str(error), "error")
            return render_template("budgets.html", categories=CATEGORIES, values=request.form), 422
        with open_book() as book:
            book.set_budgets(chosen)
        flash("Budgets saved.", "done")
        return redirect(url_for("main.budgets"))
    with open_book() as book:
        values = {name: f"{paise / 100:.2f}".removesuffix(".00")
                  for name, paise in book.budgets().items()}
    return render_template("budgets.html", categories=CATEGORIES, values=values)


@bp.get("/year")
@login_required
def year():
    this_month = Month.of(today())
    start = this_month.shift(-11)
    with open_book() as book:
        expenses = book.find(start.first, this_month.last)
    months = monthly_totals(expenses, this_month)
    used = [(m, total) for m, total in months if total]
    return render_template(
        "year.html", months=months, top=nice_ceiling(max(t for _, t in months)),
        total=sum(t for _, t in months), this_month=this_month,
        highest=max(used, key=lambda pair: pair[1], default=None),
        biggest=sorted(expenses, key=lambda e: e.paise, reverse=True)[:5],
    )


@bp.route("/files", methods=["GET", "POST"])
@login_required
def files():
    skipped = []
    if request.method == "POST":
        upload = request.files.get("file")
        try:
            if not upload or not upload.filename:
                raise InvalidEntry("Choose a CSV file first.")
            results = list(read_csv(upload.read()))
        except InvalidEntry as error:
            flash(str(error), "error")
        else:
            good = [result for _, result in results if isinstance(result, Expense)]
            skipped = [(row, result) for row, result in results if isinstance(result, InvalidEntry)]
            with open_book() as book:
                added = book.add_many(good)
            flash(f"Added {added} {'entry' if added == 1 else 'entries'}.", "done")
    return render_template("files.html", skipped=skipped, categories=CATEGORIES)


@bp.get("/export.<any(csv, json):kind>")
@login_required
def export(kind):
    with open_book() as book:
        expenses = book.everything()
    exporter = EXPORTERS[kind]
    return Response(
        exporter.lines(expenses), mimetype=exporter.mimetype,
        headers={"Content-Disposition": f"attachment; filename=khata.{kind}"},
    )


@bp.get("/api/month/<text>")
@login_required
def api_month(text):
    chosen = month_or_404(text)
    with open_book() as book:
        report = month_report(chosen, book.in_month(chosen), book.budgets(), today())
    return jsonify(
        month=str(chosen), spent=report.spent / 100, budget=report.budget / 100,
        categories={line.name: line.spent / 100 for line in report.by_category},
    )


@bp.get("/api/rates")
@login_required
def api_rates():
    try:
        return jsonify(rates_for(today().isoformat()))
    except (requests.RequestException, KeyError, ValueError):
        return jsonify(error="Exchange rates are unavailable right now."), 503


@bp.get("/how-it-works")
def how_it_works():
    return render_template("concepts.html", levels=CONCEPTS)
