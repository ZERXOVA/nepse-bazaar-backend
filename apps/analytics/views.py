from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.portfolio import services as portfolio

from . import services


def view(function):
    return api_view(["GET"])(lambda request: Response(function(request.user)))


overview = view(lambda user: {**portfolio.overview(user), "risk": services.risk(user)})
performance = view(portfolio.overview)
allocation = view(services.allocation)
risk = view(services.risk)
stocks = view(services.per_stock)
behaviour = view(services.behaviour)
