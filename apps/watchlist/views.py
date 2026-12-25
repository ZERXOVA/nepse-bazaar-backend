from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from services import market_data

from .serializers import AddSerializer


def add(user, symbol):
    symbol = market_data.quote(symbol)["symbol"]
    _, created = user.watchlist.get_or_create(symbol=symbol)
    return Response({"symbol": symbol}, status=201 if created else 200)


@api_view(["GET", "POST"])
def watchlist(request):
    if request.method == "POST":
        serializer = AddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return add(request.user, serializer.validated_data["symbol"])
    try:
        stocks = market_data.stocks()["data"]
    except market_data.ServiceUnavailable:
        stocks = {}
    return Response([{"symbol": i.symbol, "added_at": i.created_at, "stock": stocks.get(i.symbol)}
                     for i in request.user.watchlist.all()])


@api_view(["POST", "DELETE"])
def watchlist_item(request, symbol):
    if request.method == "POST":
        return add(request.user, symbol)
    deleted, _ = request.user.watchlist.filter(symbol=symbol.upper()).delete()
    if not deleted:
        raise NotFound("Not in your watchlist.")
    return Response(status=204)
