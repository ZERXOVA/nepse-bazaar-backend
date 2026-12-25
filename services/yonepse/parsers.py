"""Turn raw Yonepse JSON into our own format. A parser raises an error on bad data,
so bad responses are never cached. Numbers are kept as strings to stay exact."""
from decimal import Decimal


def number(value):
    """Return a clean number string, or None if missing or invalid."""
    try:
        result = Decimal(str(value).replace(",", ""))
    except ArithmeticError:
        return None
    return str(result) if result.is_finite() else None


def parse_live(raw):
    stocks = {}
    for row in raw:
        symbol, ltp = str(row.get("symbol", "")).upper(), number(row.get("ltp"))
        if not symbol or ltp is None or Decimal(ltp) <= 0:
            continue
        stocks[symbol] = {
            "symbol": symbol,
            "name": row.get("name", ""),
            "ltp": ltp,
            **{key: number(row.get(key)) for key in (
                "previous_close", "change", "percent_change", "high", "low",
                "volume", "turnover", "trades", "market_cap")},
            "price_time": row.get("last_updated"),
        }
    if not stocks:
        raise ValueError("No valid stocks in live data")
    return stocks


def parse_status(raw):
    return {"is_open": str(raw["is_open"]).lower() == "true", "last_checked": raw.get("last_checked")}


def parse_list(raw):
    if not isinstance(raw, list):
        raise ValueError("Expected a list")
    return raw


def parse_dict(raw):
    if not isinstance(raw, dict):
        raise ValueError("Expected an object")
    return raw


def parse_depth(raw):
    return {"supply": raw["supplyList"], "demand": raw["demandList"]}


def parse_notices(raw):
    return parse_list(raw["general"])


def parse_dividends(raw):
    """Records store the symbol as a position in the 'symbols' list."""
    rows = []
    for record in raw["records"]:
        row = dict(zip(raw["columns"], record))
        row["symbol"] = raw["symbols"][row["symbol"]]
        rows.append(row)
    return rows
