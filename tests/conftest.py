import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from khata import create_app  # noqa: E402


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE": tmp_path / "test.db", "SECRET_KEY": "test", "TESTING": True})


class Visitor:
    """A browser that remembers its form token."""

    def __init__(self, app):
        self.client = app.test_client()

    def get(self, path):
        return self.client.get(path)

    def post(self, path, **data):
        self.client.get("/login")
        with self.client.session_transaction() as session:
            data.setdefault("csrf", session["csrf"])
        return self.client.post(path, data=data, follow_redirects=True)


@pytest.fixture
def new_visitor(app):
    def make(username):
        visitor = Visitor(app)
        visitor.post("/register", username=username, password="correct horse")
        return visitor
    return make


@pytest.fixture
def asha(new_visitor):
    return new_visitor("asha")
