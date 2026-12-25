from decimal import Decimal

from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny

from config.api_utils import market_response, paginate, search
from services import market_data


def public_get(function):
    return api_view(["GET"])(permission_classes([AllowAny])(function))


@public_get
def stock_list(request):
    result = market_data.stocks()
    items = search(list(result["data"].values()), request, "symbol", "name")
    sector = request.GET.get("sector")
    if sector:
        sector_of = market_data.sector_of()
        items = [i for i in items if sector_of.get(i["symbol"], "").lower() == sector.lower()]
    page, meta = paginate(items, request)
    return market_response(result, page, **meta)


@public_get
def stock_detail(request, symbol):
    result = market_data.stocks()
    stock = result["data"].get(symbol.upper())
    if not stock:
        raise NotFound("Stock not found.")
    return market_response(result, {**stock, "sector": market_data.sector_of().get(stock["symbol"])})


def movers(request, gaining):
    result = market_data.stocks()
    rows = [s for s in result["data"].values()
            if s["percent_change"] and (Decimal(s["percent_change"]) > 0) == gaining
            and Decimal(s["percent_change"]) != 0]
    rows.sort(key=lambda s: Decimal(s["percent_change"]), reverse=gaining)
    page, meta = paginate(rows, request)
    return market_response(result, page, **meta)


@public_get
def gainers(request):
    return movers(request, True)


@public_get
def losers(request):
    return movers(request, False)


@public_get
def depth(request):
    """Supply and demand for the whole market. Empty lists mean the source has none right now."""
    return market_response(market_data.depth())


@public_get
def market_status(request):
    return market_response(market_data.status())


@public_get
def indices(request):
    return market_response(market_data.indices())


@public_get
def sectors(request):
    result = market_data.sectors()
    data = [{"sector": name, "stocks": len(rows)} for name, rows in result["data"].items()]
    return market_response(result, data)


@public_get
def summary(request):
    return market_response(market_data.summary())


@public_get
def history(request, symbol):
    try:
        months = min(max(int(request.GET.get("months", 3)), 1), 12)
    except ValueError:
        months = 3
    return market_response(market_data.history(symbol.upper(), months), symbol=symbol.upper())


@public_get
def ohlc(request, symbol):
    return market_response(market_data.ohlc(symbol.upper()), symbol=symbol.upper())
