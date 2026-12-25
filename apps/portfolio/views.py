from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.trading import engine

from . import services


@api_view(["GET"])
def portfolio(request):
    engine.process_pending(request.user)
    return Response({**services.overview(request.user), "holdings": services.holdings(request.user)})


@api_view(["GET"])
def holding_list(request):
    engine.process_pending(request.user)
    return Response(services.holdings(request.user))


@api_view(["GET"])
def holding_detail(request, symbol):
    for row in services.holdings(request.user):
        if row["symbol"] == symbol.upper():
            return Response(row)
    raise NotFound("You do not hold this stock.")


@api_view(["GET"])
def performance(request):
    engine.process_pending(request.user)
    return Response(services.overview(request.user))
