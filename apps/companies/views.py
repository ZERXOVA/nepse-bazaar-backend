from rest_framework.exceptions import NotFound

from apps.market.views import public_get
from config.api_utils import market_response, paginate, search
from services import market_data


def find(rows, symbol):
    return next((r for r in rows if str(r.get("symbol", "")).upper() == symbol.upper()), None)


@public_get
def company_list(request):
    result = market_data.securities()
    page, meta = paginate(search(result["data"], request, "symbol", "companyName", "sectorName"), request)
    return market_response(result, page, **meta)


@public_get
def company_detail(request, symbol):
    result = market_data.securities()
    company = find(result["data"], symbol)
    if not company:
        raise NotFound("Company not found.")
    profile = find(market_data.profiles()["data"], symbol)
    return market_response(result, {**company, "profile": profile})


@public_get
def financials(request, symbol):
    result = market_data.financials()
    row = find(result["data"], symbol)
    if not row:
        raise NotFound("No financial data for this symbol.")
    return market_response(result, row["reports"], symbol=symbol.upper())
