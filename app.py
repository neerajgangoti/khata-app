"""Start here: python app.py (development) or gunicorn app:app (hosting)."""
import os

from khata import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("KHATA_DEBUG") == "1")
