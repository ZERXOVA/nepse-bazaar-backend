"""The ONLY place the rest of the app gets market data from.
To use another provider later, rewrite this file and keep the same return format."""
from decimal import Decimal

from django.conf import settings
from rest_framework.exceptions import APIException, NotFound

from services import ohlc as ohlc_source
from services.cache import market_cache as mc
from services.yonepse import client, endpoints as ep, parsers

_price_listeners = []


class ServiceUnavailable(APIException):
    status_code = 503
    default_detail = "Market data is temporarily unavailable. Please try again soon."


def on_new_prices(function):
    _price_listeners.append(function)


def _get(path, ttl, parser):
    try:
        return mc.get_cached(path, ttl, lambda: parser(client.fetch_json(path)))
    except mc.MarketDataUnavailable:
        raise ServiceUnavailable()


def stocks():
    result = _get(ep.LIVE, mc.MARKET, parsers.parse_live)
    if result["refreshed"]:
        for listener in _price_listeners:
            listener()
    return result


def quote(symbol):
    """Standard price object used by trading and portfolio."""
    result = stocks()
    stock = result["data"].get(symbol.upper())
    if not stock:
        raise NotFound(f"Unknown stock symbol: {symbol.upper()}")
    return {"symbol": stock["symbol"], "price": Decimal(stock["ltp"]),
            "price_time": stock["price_time"] or result["last_updated"],
            "last_updated": result["last_updated"], "stale": result["stale"]}


def price_map():
    """{symbol: Decimal price}. Empty if no data at all."""
    try:
        return {s: Decimal(v["ltp"]) for s, v in stocks()["data"].items()}
    except ServiceUnavailable:
        return {}


def is_market_open():
    if settings.SIMULATE_MARKET_OPEN:
        return True
    try:
        return status()["data"]["is_open"]
    except ServiceUnavailable:
        return False


def status():
    return _get(ep.STATUS, mc.MARKET, parsers.parse_status)


def indices():
    return _get(ep.INDICES, mc.MARKET, parsers.parse_list)


def sector_indices():
    return _get(ep.SECTOR_INDICES, mc.MARKET, parsers.parse_list)


def summary():
    return _get(ep.SUMMARY, mc.MARKET, parsers.parse_list)


def depth():
    return _get(ep.SUPPLY_DEMAND, mc.MARKET, parsers.parse_depth)


def securities():
    return _get(ep.SECURITIES, mc.REFERENCE, parsers.parse_list)


def sectors():
    return _get(ep.SECTORS, mc.REFERENCE, parsers.parse_dict)


def sector_of():
    try:
        return {row["symbol"]: name for name, rows in sectors()["data"].items() for row in rows}
    except ServiceUnavailable:
        return {}


def profiles():
    return _get(ep.PROFILES, mc.DAILY, parsers.parse_list)


def financials():
    return _get(ep.FINANCIALS, mc.DAILY, parsers.parse_list)


def ipos():
    upcoming = _get(ep.IPO_UPCOMING, mc.DAILY, parsers.parse_list)
    old = _get(ep.IPO_OLD, mc.DAILY, parsers.parse_list)
    return {**upcoming, "data": {"upcoming": upcoming["data"], "old": old["data"]},
            "stale": upcoming["stale"] or old["stale"]}


def dividends():
    return _get(ep.DIVIDENDS, mc.DAILY, parsers.parse_dividends)


def notices():
    return _get(ep.NOTICES, mc.DAILY, parsers.parse_notices)


def disclosures():
    return _get(ep.DISCLOSURES, mc.DAILY, parsers.parse_list)


def ohlc(symbol):
    try:
        result = ohlc_source.daily(symbol)
    except mc.MarketDataUnavailable:
        raise ServiceUnavailable()
    if result is None:
        raise NotFound("Stock not found.")
    return result


def history(symbol, months):
    manifest = _get(ep.LTP_MANIFEST, mc.MARKET, parsers.parse_dict)
    points, stale = [], manifest["stale"]
    for month in manifest["data"]["availableMonths"][-months:]:
        shard = _get(ep.ltp_month(month), mc.DAILY if month != manifest["data"]["latestDate"][:7] else mc.MARKET,
                     parsers.parse_dict)
        stale = stale or shard["stale"]
        data = shard["data"]
        for row in data["series"].get(symbol, []):
            point = dict(zip(data["columns"], row))
            point["date"] = data["dates"][point.pop("dateIndex")]
            points.append(point)
    return {"data": points, "last_updated": manifest["last_updated"], "stale": stale}
