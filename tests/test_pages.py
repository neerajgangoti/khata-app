import io

import requests

from cli import main as cli
from khata import rates
from khata.database import Database

TEA = {"spent_on": "2026-12-05", "item": "Masala chai", "category": "Food", "amount": "20.50"}


def test_private_pages_need_sign_in(app):
    reply = app.test_client().get("/month/2026-12")
    assert reply.status_code == 302 and reply.location == "/login"


def test_add_edit_delete_restore(asha):
    page = asha.post("/expenses", **TEA).text
    assert "Masala chai" in page and "₹20.50" in page

    page = asha.post("/expenses/1", **TEA | {"amount": "25"}).text
    assert "₹25.00" in page

    assert "/expenses/1/restore" in asha.post("/expenses/1/delete", month="2026-12").text
    assert "Masala chai" not in asha.get("/month/2026-12").text
    asha.post("/expenses/1/restore", month="2026-12")
    assert "Masala chai" in asha.get("/month/2026-12").text


def test_bad_entry_keeps_what_was_typed(asha):
    reply = asha.post("/expenses", **TEA | {"amount": "abc"}, month="2026-12")
    assert reply.status_code == 422
    assert "Enter the amount as a number" in reply.text and 'value="Masala chai"' in reply.text


def test_people_cannot_touch_each_others_entries(asha, new_visitor):
    asha.post("/expenses", **TEA)
    ravi = new_visitor("ravi")
    assert ravi.get("/expenses/1").status_code == 404
    assert ravi.post("/expenses/1", **TEA).status_code == 404
    assert ravi.post("/expenses/1/delete", month="2026-12").status_code == 404
    assert "Masala chai" not in ravi.get("/export.csv").text
    assert "Masala chai" in asha.get("/month/2026-12").text


def test_forms_need_a_token(asha):
    assert asha.post("/expenses", **TEA, csrf="wrong").status_code == 400


def test_script_tags_are_shown_as_text(asha):
    page = asha.post("/expenses", **TEA | {"item": "<script>x</script>"}).text
    assert "<script>x" not in page and "&lt;script&gt;" in page


def test_sign_out_and_in(asha):
    asha.post("/logout")
    assert "wrong" in asha.post("/login", username="asha", password="nope").text
    assert asha.post("/login", username="ASHA", password="correct horse").request.path.startswith("/month/")


def test_usernames_are_unique(asha, app):
    from conftest import Visitor
    assert "taken" in Visitor(app).post("/register", username="Asha", password="correct horse").text


def test_search_and_budgets(asha):
    asha.post("/expenses", **TEA)
    assert "Masala chai" in asha.get("/month/2026-12?q=CHAI").text
    assert "No entries match" in asha.get("/month/2026-12?q=rent").text
    asha.post("/budgets", Food="10")
    assert "₹11 over" in asha.get("/month/2026-12").text  # 20.50 against 10


def test_import_page(asha):
    file = (io.BytesIO(b"date,item,category,amount\n2026-12-01,Tea,Food,20\n2026-12-01,Tea,Food,x\n"), "a.csv")
    page = asha.post("/files", file=file).text
    assert "Added 1 entry" in page and "Row 3" in page


def test_api(asha):
    asha.post("/expenses", **TEA)
    assert asha.get("/api/month/2026-12").json["categories"] == {"Food": 20.5}


def test_rates(asha, monkeypatch):
    rates.rates_for.cache_clear()
    monkeypatch.setattr(rates, "rupees_for_one", lambda currency: 80.0)
    assert asha.get("/api/rates").json["USD"] == 80.0
    rates.rates_for.cache_clear()

    def offline(currency):
        raise requests.ConnectionError
    monkeypatch.setattr(rates, "rupees_for_one", offline)
    assert asha.get("/api/rates").status_code == 503


def test_demo_and_every_page(app):
    from conftest import Visitor
    visitor = Visitor(app)
    assert visitor.post("/demo").status_code == 200
    for path in ("/", "/year", "/budgets", "/files", "/how-it-works", "/export.json"):
        assert visitor.client.get(path, follow_redirects=True).status_code == 200
    assert visitor.get("/month/2026-13").status_code == 404


def test_failed_transaction_saves_nothing(tmp_path):
    db = Database(tmp_path / "x.db")
    db.create_tables()
    try:
        with db.transaction() as conn:
            conn.execute("INSERT INTO users (username, password_hash) VALUES ('a', 'b')")
            raise RuntimeError
    except RuntimeError:
        pass
    with db.transaction() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_terminal(asha, app, capsys):
    assert cli(["asha", "add", "Tea", "20", "Food"], app) == 0
    assert cli(["asha", "report"], app) == 0
    assert "₹20.00" in capsys.readouterr().out
    assert cli(["nobody", "report"], app) == 1
