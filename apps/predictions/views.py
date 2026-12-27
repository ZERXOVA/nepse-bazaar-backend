# DRF's default settings already require a logged-in user (JWT).
from rest_framework.decorators import api_view

from config.api_utils import market_response

from . import services


@api_view(["GET"])
def stock_list(request):
    result, rows = services.supported_stocks()
    return market_response(result, rows)


@api_view(["GET"])
def predict(request, symbol):
    result, data = services.predict(symbol.upper())
    return market_response(result, data, symbol=symbol.upper())
