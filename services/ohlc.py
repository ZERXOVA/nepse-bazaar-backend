"""Daily open, high, low and close from the public CSV repository
github.com/menaceXnadin/nepse-historical-market-data-csv (updated every evening)."""
import csv
import io
import re

import requests
from django.conf import settings

from services.cache import market_cache as mc

SYMBOL = re.compile(r"^[A-Z0-9]+(/[A-Z0-9]+)?$")
TTL = 6 * 60 * 60
MAX_DAYS = 750  # about three trading years
FIELDS = ("open", "high", "low", "close")


def fetch_text(path):
    response = requests.get(settings.OHLC_BASE_URL + path, timeout=20)
    if response.status_code == 404:  # no file for this symbol
        return ""
    response.raise_for_status()
    return response.text


def parse(text):
    """Keep only date and OHLC. Bad rows are skipped, one row per date."""
    days = {}
    for row in csv.DictReader(io.StringIO(text)):
        try:
            values = {key: float(row[key]) for key in FIELDS}
        except (KeyError, TypeError, ValueError):
            continue
        if min(values.values()) > 0:
            days[row["time"]] = {"date": row["time"], **values}
    return [days[d] for d in sorted(days)][-MAX_DAYS:]


def daily(symbol):
    if not SYMBOL.match(symbol):
        return None
    # Unadjusted prices are what actually traded, so they match the prices used for orders.
    path = f"data/stock/unadjusted/{symbol.replace('/', '_')}_unadjusted.csv"
    return mc.get_cached(f"ohlc:{symbol}", TTL, lambda: parse(fetch_text(path)))
