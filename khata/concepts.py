"""What each Python idea does in this project. Shown on the How it works page."""

CONCEPTS = {
    "Beginner": [
        ("Strings and f-strings", "formatting.py", "Writes money the Indian way: ₹12,34,567.00"),
        ("Conditions", "auth.py", "Checks usernames and passwords"),
        ("Loops", "sample.py", "Goes through 400 days to fill the demo book"),
        ("Tuples, lists, dictionaries", "models.py, reports.py", "Hold categories, days and budgets"),
        ("Functions", "models.py", "parse_rupees turns typed text into exact paise"),
    ],
    "Intermediate": [
        ("Comprehensions and lambda", "reports.py", "Total and sort spending by category"),
        ("Files, CSV and JSON", "importer.py, exporters.py", "Bring entries in and take them out"),
        ("Exceptions", "models.py, importer.py", "Explain a bad entry without losing the good ones"),
        ("Classes", "book.py", "Book keeps all SQL for one user in one place"),
        ("Inheritance and polymorphism", "exporters.py", "CSV and JSON exporters share one shape"),
        ("Regular expressions", "models.py", "Read months such as 2026-12"),
        ("Web API", "rates.py", "Gets exchange rates"),
    ],
    "Advanced": [
        ("Generators", "exporters.py, importer.py", "Handle a file one row at a time"),
        ("Decorators", "auth.py, tools.py", "Require sign-in, retry and time a call"),
        ("Context managers", "database.py", "Save every change, or none if something fails"),
        ("Dataclasses and type hints", "models.py, reports.py", "Describe an expense, a month and a report"),
        ("Threads and caching", "rates.py", "Fetch three rates at once, then remember them"),
        ("SQL", "database.py, book.py", "Tables, an index and safe ? parameters"),
        ("Pattern matching", "cli.py", "Picks the terminal command to run"),
        ("Logging", "tools.py", "Records how long slow calls take"),
        ("Tests", "tests/", "Check the sums, the pages and the privacy rules"),
    ],
}
