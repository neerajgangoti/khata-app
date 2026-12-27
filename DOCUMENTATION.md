# Khata: complete documentation

Khata is an expense book built with Python, Flask and SQLite. This guide explains how the app works from start to finish, what each file does, and where each Python concept is used.

## Contents

1. [Set up and run](#1-set-up-and-run)
2. [The big picture](#2-the-big-picture)
3. [Project files](#3-project-files)
4. [What happens when the app starts](#4-what-happens-when-the-app-starts)
5. [Main flows, step by step](#5-main-flows-step-by-step)
6. [Database](#6-database)
7. [Pages and API](#7-pages-and-api)
8. [Python concepts and where they are used](#8-python-concepts-and-where-they-are-used)
9. [Security](#9-security)
10. [Tests](#10-tests)
11. [Settings](#11-settings)
12. [Common errors](#12-common-errors)
13. [How to add a feature](#13-how-to-add-a-feature)

## 1. Set up and run

You need Python 3.10 or newer. Open a terminal in the `khata-app` folder.

**Windows (Command Prompt)**

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

**macOS and Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and choose **Open a demo book**. Press `Ctrl+C` in the terminal to stop the app.

| Package | Why it is needed |
| --- | --- |
| `flask` | Web pages, forms, sessions |
| `requests` | Gets exchange rates from a web API |
| `tzdata` | Time zone data, which Windows does not include |
| `gunicorn` | Runs the app on a Linux hosting server; not used on Windows |

## 2. The big picture

Each layer has one job and only talks to the layer below it.

```mermaid
flowchart TD
    A[Browser] -->|request| B[routes.py and auth.py<br>read the request, choose the page]
    B --> C[models.py<br>check and clean the input]
    B --> D[book.py<br>all SQL for one user]
    D --> E[database.py<br>open, save or undo]
    E --> F[(khata.db)]
    B --> G[reports.py<br>totals and budgets]
    B --> H[templates<br>build the HTML]
    H -->|page| A
```

This split makes the code easier to change. For example, moving to PostgreSQL would mainly affect `database.py`, `book.py` and the account queries in `auth.py`.

## 3. Project files

```text
khata-app/
├── app.py                    starts the app
├── cli.py                    the same book from a terminal
├── wsgi_pythonanywhere.py    code to paste in when hosting
├── requirements.txt          packages to install
├── sample-import.csv         a file for trying the import page
├── README.md                 short introduction
├── DOCUMENTATION.md          this guide
├── data/                     created on first run: database and secret key
├── khata/
│   ├── __init__.py           builds and configures the app
│   ├── auth.py               accounts, sign-in, demo, form protection
│   ├── routes.py             all other pages and the API
│   ├── models.py             Expense, Month and input rules
│   ├── database.py           tables and transactions
│   ├── book.py               SQL for expenses and budgets
│   ├── reports.py            calculations
│   ├── formatting.py         ₹12,34,567 style numbers
│   ├── importer.py           reads CSV files
│   ├── exporters.py          writes CSV and JSON files
│   ├── rates.py              exchange rates
│   ├── tools.py              @timed and @retry decorators
│   ├── sample.py             invented entries for the demo
│   ├── concepts.py           text for the How it works page
│   ├── templates/            HTML pages
│   └── static/               CSS, JavaScript, fonts, icons
└── tests/                    46 automated tests
```

**Reading order for a beginner:** `formatting.py`, `models.py`, `reports.py`, `database.py`, `book.py`, `auth.py`, `routes.py`.

## 4. What happens when the app starts

Running `python app.py` calls `create_app()` in `khata/__init__.py`, which does this in order:

1. Turns on logging.
2. Creates the `data` folder if it does not exist.
3. Loads the secret key, or makes one on the first run and saves it in `data/secret.key`.
4. Creates the database tables if they do not exist.
5. Adds the `inr` and `inr_short` filters, so templates can write `{{ amount|inr }}`.
6. Registers the pages from `auth.py` and `routes.py`.
7. Adds security headers and friendly error pages.

A function that builds the app, called an application factory, lets each test create its own app with an empty database.

## 5. Main flows, step by step

### Every request

Before any page runs, two functions in `auth.py` run first:

1. `check_form_token()` rejects a form that did not come from this website.
2. `load_user()` finds who is signed in and stores them in `g.user`.

Private pages also have `@login_required`, which sends visitors to the sign-in page.

### Create an account and sign in

1. `register()` reads the username and password.
2. `problem_with()` checks them and returns a message if something is wrong.
3. `generate_password_hash()` turns the password into a hash. The real password is never stored.
4. `sign_in()` clears the old session and saves the user's id in a signed cookie.
5. At the next sign-in, `check_password_hash()` compares the typed password with the hash.

### Add an expense

```mermaid
sequenceDiagram
    participant B as Browser
    participant R as routes.py
    participant M as models.py
    participant K as book.py
    participant D as khata.db
    B->>R: POST /expenses
    R->>M: Expense.from_text(date, item, category, amount)
    alt input is wrong
        M-->>R: InvalidEntry with a helpful message
        R-->>B: same page, typed values kept
    else input is right
        M-->>R: Expense
        R->>K: book.add(expense)
        K->>D: INSERT
        R-->>B: redirect to that month
    end
```

The redirect at the end matters: without it, refreshing the page would add the expense twice.

For the amount `1,250.50`, `parse_rupees()` removes the comma, turns the text into a `Decimal`, and returns `125050` paise. Whole numbers of paise keep every total exact.

### Show a month

1. `month()` turns the address `/month/2026-12` into a `Month` object.
2. `book.in_month()` gets the entries, and `book.budgets()` gets the limits.
3. `month_report()` calculates the total, the amount left, the daily chart and the category bars.
4. `month.html` displays the result.
5. After the page loads, `app.js` asks `/api/rates` for exchange rates.

### Delete and undo

Deleting sets `deleted = 1` on the row instead of removing it. **Undo** sets it back to `0`. This is called a soft delete.

### Import a CSV

1. `read_csv()` checks that the headings are `date,item,category,amount`.
2. It yields one result for each row: an `Expense` if the row is good, or an `InvalidEntry` if it is not.
3. `files()` saves the good rows and lists the bad ones with their row numbers.

Try `sample-import.csv`: two rows are added, and row 4 is reported because its amount is `abc`.

### Export

`export()` picks an exporter from the `EXPORTERS` dictionary. The exporter yields the file piece by piece, and Flask sends each piece to the browser.

### Demo book

`demo()` creates a temporary user, fills their book from `sample.py`, and signs the visitor in. It also deletes demo users more than one day old.

## 6. Database

SQLite keeps everything in one file, `data/khata.db`.

```mermaid
erDiagram
    users ||--o{ expenses : has
    users ||--o{ budgets : sets
    users {
        int id
        text username
        text password_hash
        int is_demo
        text created_at
    }
    expenses {
        int id
        int user_id
        text spent_on
        text item
        text category
        int paise
        int deleted
    }
    budgets {
        int user_id
        text category
        int paise
    }
```

- One user has many expenses, and at most one budget for each category.
- Deleting a user also deletes their expenses and budgets (`ON DELETE CASCADE`).
- An index on user and date keeps month pages fast as the book grows.

To start again with an empty database, stop the app and delete the `data` folder. **This permanently deletes every account and entry.**

## 7. Pages and API

| Method | Address | Function | What it does |
| --- | --- | --- | --- |
| GET, POST | `/login` | `auth.login` | Sign in |
| GET, POST | `/register` | `auth.register` | Create an account |
| POST | `/demo` | `auth.demo` | Open a demo book |
| POST | `/logout` | `auth.logout` | Sign out |
| GET | `/` | `home` | Go to the current month |
| GET | `/month/2026-12` | `month` | Month page; accepts `?q=` and `?category=` |
| POST | `/expenses` | `add_expense` | Add an expense |
| GET, POST | `/expenses/5` | `edit_expense` | Edit expense 5 |
| POST | `/expenses/5/delete` | `delete_or_restore` | Delete it |
| POST | `/expenses/5/restore` | `delete_or_restore` | Undo the delete |
| GET, POST | `/budgets` | `budgets` | See and set budgets |
| GET | `/year` | `year` | Last twelve months |
| GET, POST | `/files` | `files` | Import a CSV |
| GET | `/export.csv`, `/export.json` | `export` | Download every entry |
| GET | `/api/month/2026-12` | `api_month` | Month totals as JSON |
| GET | `/api/rates` | `api_rates` | Rupees for one USD, EUR and GBP |
| GET | `/how-it-works` | `how_it_works` | Concepts page |

The API uses the same sign-in as the website. Example reply from `/api/month/2026-12`:

```json
{"month": "2026-12", "spent": 20.5, "budget": 9000.0, "categories": {"Food": 20.5}}
```

## 8. Python concepts and where they are used

### Beginner

| Concept | File | Where |
| --- | --- | --- |
| Variables and constants | `models.py` | `CATEGORIES`, `MAX_PAISE` |
| f-strings | `formatting.py` | `inr()` |
| Slicing | `formatting.py` | `digits[:-3]` in `group_indian()` |
| `if` / `elif` / `else` | `reports.py` | `days_left` in `month_report()` |
| `for` loop | `sample.py` | `sample_expenses()` |
| `while` loop | `formatting.py` | `group_indian()` |
| Tuple | `models.py` | `CATEGORIES` |
| List | `reports.py` | `by_day` |
| Dictionary | `book.py` | `budgets()` |
| Set | `importer.py` | `COLUMNS - headings` finds missing headings |
| Functions and default values | `book.py` | `find(first, last, words="", category="")` |

**`while` loop, slicing and lists: Indian number grouping**

```python
def group_indian(number: int) -> str:
    digits = str(number)
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.append(head[-2:])
        head = head[:-2]
    return ",".join(groups[::-1] + [tail])
```

For `1234567`, the last three digits are `567`. The loop then takes two digits at a time from the rest, giving `34` and `12`. Joined in reverse order, that is `12,34,567`.

### Intermediate

| Concept | File | Where |
| --- | --- | --- |
| List comprehension | `reports.py` | `lines` in `month_report()` |
| Dictionary comprehension | `book.py` | `budgets()` |
| `lambda` and sorting | `reports.py` | `key=lambda line: line.spent` |
| `Counter` | `reports.py` | `totals_by()` |
| Custom exception | `models.py` | `InvalidEntry` |
| `try` / `except` / `finally` | `database.py` | `transaction()` |
| CSV and JSON | `importer.py`, `exporters.py` | `read_csv()`, `lines()` |
| `pathlib` | `__init__.py` | `load_secret_key()` |
| Regular expressions | `models.py` | `Month.from_text()` |
| Web API | `rates.py` | `rupees_for_one()` |
| Class | `book.py` | `Book` |
| Encapsulation | `book.py` | `_conn`, `_user_id` |
| Class method, static method | `models.py`, `book.py` | `Expense.from_text()`, `Book._to_expense()` |
| Property | `reports.py` | `MonthReport.left` |
| Abstraction, inheritance, polymorphism | `exporters.py` | `Exporter` and its two children |

**Inheritance and polymorphism: one job, two formats**

```python
class Exporter(ABC):
    @abstractmethod
    def lines(self, expenses): ...

class CsvExporter(Exporter): ...
class JsonExporter(Exporter): ...

EXPORTERS = {"csv": CsvExporter(), "json": JsonExporter()}
```

This is shortened from `exporters.py`. The export page calls `lines()` without knowing which format it has. To add a format, write one more class and add it to the dictionary and the page address.

**Custom exception: errors people can act on**

```python
except InvalidOperation:
    raise InvalidEntry("Enter the amount as a number, like 250 or 99.50.") from None
```

Pages catch only `InvalidEntry` and show its message. An unexpected error is not hidden, so a real bug still appears in the log.

### Advanced

| Concept | File | Where |
| --- | --- | --- |
| Generator (`yield`) | `importer.py`, `exporters.py`, `sample.py` | `read_csv()`, `lines()` |
| Decorator | `auth.py` | `login_required()` |
| Decorator with settings | `tools.py` | `retry(times, on, wait)` |
| Context manager | `database.py`, `routes.py` | `transaction()`, `open_book()` |
| Dataclass | `models.py`, `reports.py` | `Expense`, `Month`, `MonthReport` |
| Type hints | most files | `def parse_rupees(text: str) -> int` |
| Threads | `rates.py` | `ThreadPoolExecutor` in `rates_for()` |
| Caching | `rates.py` | `@lru_cache` on `rates_for()` |
| Walrus operator `:=` | `auth.py` | `if problem := problem_with(...)` |
| Pattern matching | `cli.py` | `match args.command` |
| Logging | `tools.py` | `timed()` |
| SQL | `database.py`, `book.py` | tables, index, `?` values |
| Closures | `tools.py` | `wrapper` remembers `times`, `on` and `wait` |

**Context manager: save everything or nothing**

```python
try:
    yield conn
    conn.commit()
except BaseException:
    conn.rollback()
    raise
finally:
    conn.close()
```

Code inside `with database.transaction() as conn:` runs at `yield`. If it finishes, the changes are saved. If it fails, they are undone. The connection closes either way.

**Decorator: protect a page with one line**

```python
def login_required(view):
    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapper
```

**Threads and cache: three requests at once, then none**

```python
@lru_cache(maxsize=2)
@timed
def rates_for(day: str) -> dict[str, float]:
    with ThreadPoolExecutor(max_workers=len(CURRENCIES)) as pool:
        return dict(zip(CURRENCIES, pool.map(rupees_for_one, CURRENCIES)))
```

The three currencies are fetched together. `@lru_cache` remembers the answer for that day, so later page loads make no request.

**Not used: `asyncio` and `multiprocessing`.** Three short requests suit threads, and the app has no heavy calculation.

## 9. Security

| Risk | Protection | File |
| --- | --- | --- |
| Stolen database reveals passwords | Only password hashes are stored | `auth.py` |
| SQL injection | Values are passed with `?`, never joined into SQL | `book.py`, `auth.py` |
| One user opening another's entries | Every expense and budget query includes the user's id | `book.py` |
| Another site submitting a form (CSRF) | Each form carries a secret token | `auth.py` |
| Script typed as an item name (XSS) | Templates escape text, and a content policy blocks inline scripts | templates, `__init__.py` |
| Spreadsheet formulas in an export | `_safe()` adds `'` before `=`, `+`, `-` and `@` | `exporters.py` |
| Very large uploads | 1 MB limit | `__init__.py` |

**Still missing:** password reset and a limit on sign-in attempts. Add both before real people use the app.

Never upload the `data` folder to GitHub. It holds the database and secret key, and `.gitignore` already excludes it.

## 10. Tests

```bash
python -m pip install pytest
python -m pytest
```

| File | What it checks |
| --- | --- |
| `tests/test_models.py` | Amounts, dates, reports, import, export, retry |
| `tests/test_pages.py` | Sign-in, adding, editing, privacy, forms, API, demo, terminal |
| `tests/conftest.py` | Shared set-up: a new empty database and a pretend browser |

The exchange-rate test replaces the real request with a pretend one, so tests run without internet.

## 11. Settings

All are optional environment variables.

| Name | Effect | Default |
| --- | --- | --- |
| `SECRET_KEY` | Signs the session cookie | Created in `data/secret.key` |
| `KHATA_DATA` | Folder for the database | `data` in the project |
| `KHATA_HTTPS` | `1` sends the cookie over HTTPS only; use it when hosted | Off |
| `KHATA_DEBUG` | `1` reloads after edits; never use it on a public site | Off |

Example on Windows Command Prompt:

```bat
set KHATA_DEBUG=1
python app.py
```

For hosting steps, see **Put it online on PythonAnywhere** in `README.md`.

## 12. Common errors

| Message | Cause | Fix |
| --- | --- | --- |
| `No module named 'requests'` or `'flask'` | Packages are not in the Python you are using | `python -m pip install -r requirements.txt` |
| `No time zone found with key Asia/Kolkata` | `tzdata` is missing | Same command |
| `can't open file 'app.py'` | The terminal is in the wrong folder | `cd` into `khata-app` |
| `Address already in use`, or an old page appears | Another program is using port 5000 | Stop the other program, or run `python -m flask --app app run --port 5001` |
| PowerShell will not run `activate` | Scripts are blocked | Use Command Prompt, or run `.venv\Scripts\python app.py` directly |
| "That form has expired" | The page was open during a sign-in or sign-out | Reload the page and send it again |
| Sign-in does not stay after setting `KHATA_HTTPS=1` | That setting needs HTTPS | Remove it on your own computer |

## 13. How to add a feature

**Example: add an Education category**

1. In `khata/models.py`, add it to the tuple:

   ```python
   CATEGORIES = ("Food", "Travel", "Bills", "Shopping", "Health", "Fun", "Education", "Other")
   ```

2. Restart the app. The forms, budgets, filters and import all read this tuple, so they update by themselves.
3. Run `python -m pytest` to check that nothing broke.

**For a larger feature, work in this order:**

1. Put the input rules in `models.py`.
2. Add a table or column in `database.py`. New columns need `ALTER TABLE` if you already have data.
3. Add the SQL method in `book.py`.
4. Add the page function in `routes.py`.
5. Add the HTML in `templates/`.
6. Add a test in `tests/`.

Good first projects: recurring bills, a notes field on each expense, or a limit on sign-in attempts.
