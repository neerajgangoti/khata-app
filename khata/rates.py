"""Exchange rates from the free Frankfurter API, fetched in parallel."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import requests

from .tools import retry, timed

CURRENCIES = ("USD", "EUR", "GBP")
URL = "https://api.frankfurter.dev/v1/latest"


@retry(times=2, on=requests.RequestException)
def rupees_for_one(currency: str) -> float:
    response = requests.get(URL, params={"base": currency, "symbols": "INR"}, timeout=4)
    response.raise_for_status()
    return float(response.json()["rates"]["INR"])


@lru_cache(maxsize=2)
@timed
def rates_for(day: str) -> dict[str, float]:
    """Ask for every currency at once, then remember the answer for the day.

    Threads suit this work: the program is only waiting for replies.
    """
    with ThreadPoolExecutor(max_workers=len(CURRENCIES)) as pool:
        return dict(zip(CURRENCIES, pool.map(rupees_for_one, CURRENCIES)))
