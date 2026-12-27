"""Accounts, sign-in and the two checks that protect every private page."""
import functools
import hmac
import re
import secrets
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import (Blueprint, abort, current_app, flash, g, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .book import Book
from .sample import BUDGETS, sample_expenses

bp = Blueprint("auth", __name__)


def database():
    return current_app.extensions["database"]


def today():
    return datetime.now(ZoneInfo(current_app.config["TIMEZONE"])).date()


def csrf_token() -> str:
    """A secret in every form proves the form came from our own page."""
    return session.setdefault("csrf", secrets.token_hex(16))


@bp.before_app_request
def check_form_token():
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not hmac.compare_digest(sent.encode(), csrf_token().encode()):
            abort(400)


@bp.before_app_request
def load_user():
    g.user = None
    if (user_id := session.get("user_id")) and request.endpoint != "static":
        with database().transaction() as conn:
            g.user = conn.execute(
                "SELECT id, username, is_demo FROM users WHERE id = ?", (user_id,)
            ).fetchone()


@bp.app_context_processor
def template_helpers():
    return {"csrf_token": csrf_token}


def login_required(view):
    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapper


def sign_in(user_id: int):
    session.clear()
    session["user_id"] = user_id
    return redirect(url_for("main.home"))


def problem_with(username: str, password: str) -> str | None:
    if not re.fullmatch(r"\w{3,20}", username):
        return "Use 3 to 20 letters, numbers or underscores for the username."
    if len(password) < 8:
        return "Use a password with at least 8 characters."
    if username.lower().startswith("demo_"):
        return "Usernames that start with demo_ are kept for demos."
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if problem := problem_with(username, password):
            flash(problem, "error")
        else:
            try:
                with database().transaction() as conn:
                    user_id = conn.execute(
                        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                        (username, generate_password_hash(password)),
                    ).lastrowid
                return sign_in(user_id)
            except sqlite3.IntegrityError:
                flash("That username is taken. Choose another.", "error")
    return render_template("account.html", mode="register")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        with database().transaction() as conn:
            user = conn.execute(
                "SELECT id, password_hash FROM users WHERE username = ? AND is_demo = 0",
                (request.form.get("username", "").strip(),),
            ).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            return sign_in(user["id"])
        flash("The username or password is wrong.", "error")
    return render_template("account.html", mode="login")


@bp.post("/demo")
def demo():
    """Give each visitor a private demo book, and clear out old ones."""
    with database().transaction() as conn:
        conn.execute(
            "DELETE FROM users WHERE is_demo = 1 AND created_at < datetime('now', '-1 day')"
        )
        user_id = conn.execute(
            "INSERT INTO users (username, password_hash, is_demo) VALUES (?, '', 1)",
            (f"demo_{secrets.token_hex(6)}",),
        ).lastrowid
        book = Book(conn, user_id)
        book.add_many(sample_expenses(today()))
        book.set_budgets(BUDGETS)
    return sign_in(user_id)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
