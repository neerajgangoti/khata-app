# Khata

Khata is an expense book for the web, named after the red cloth-bound ledgers used in Indian shops. You write down what you spend, set a budget for each category and see what is left for the month.

It is written in Python with Flask and SQLite. The website works without a JavaScript framework.

![The month page](screenshot.png)

## What it does

- Separate accounts with hashed passwords, plus a private demo book for each visitor
- Add, edit, search and delete expenses, with undo
- Monthly budgets, a daily chart and a twelve-month view
- Import from CSV; export to CSV or JSON
- A small JSON API and a terminal command
- 46 automated tests

## Run it

You need Python 3.10 or newer. On macOS and Linux, use `python3` for the first command.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and choose **Open a demo book**.

To reload the server automatically while you edit, set the environment variable `KHATA_DEBUG=1`. Never set it on a public server.

## Run the tests

```bash
pip install pytest
python -m pytest
```

## Use the terminal

Create an account on the website first.

```bash
python cli.py asha add "Masala chai" 20 Food
python cli.py asha report
```

## How the code is organised

| File | Job |
| --- | --- |
| `app.py` | Starts the app |
| `khata/models.py` | Expense and Month, and the rules for valid input |
| `khata/database.py` | Tables and safe transactions |
| `khata/book.py` | All SQL for one user's entries |
| `khata/reports.py` | Totals and budgets, with no web or database code |
| `khata/auth.py` | Accounts, sign-in and form protection |
| `khata/routes.py` | Pages and API |
| `khata/importer.py`, `exporters.py` | CSV and JSON files |
| `khata/rates.py`, `tools.py` | Exchange rates, retry and timing |
| `cli.py` | Terminal command |

The **How it works** page in the app shows where each Python idea is used.

### Decisions worth explaining

- **Money is stored as whole paise.** Floats cannot hold 0.1 exactly, so sums would drift.
- **SQL lives in one class tied to one user.** Every query includes the user's id, and a test checks that one person cannot open another's entries.
- **Reports are plain functions.** They take a list and return numbers, so they can be tested without a server.
- **Exchange rates load after the page.** If the service is down, the page still works.

## Put it online on PythonAnywhere

1. Upload the project zip in the **Files** tab. In a Bash console, run the commands below, choosing a Python version the site offers.

   ```bash
   unzip khata-app.zip
   pip3.13 install --user -r khata-app/requirements.txt
   ```

2. In the **Web** tab, add a web app with **Manual configuration** and the same Python version.
3. Replace the contents of the WSGI configuration file with `wsgi_pythonanywhere.py`, using your username.
4. Turn on **Force HTTPS**, then click **Reload**.

On a free account, outside requests are limited to approved sites, so exchange rates may not appear. Everything else works.

## Limits

- There is no password reset, because the app does not send email.
- Sign-in attempts are not limited. Add that before using it with real people's data.
- SQLite suits a small site. Use PostgreSQL for many people writing at once.

## Ideas to add

Recurring bills, shared books for a household, and a sign-in attempt limit.

Fonts: Mukta and Yatra One, under the SIL Open Font License (in `khata/static/fonts`).
