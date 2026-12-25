from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from . import exports, services


def period(request):
    """The optional ?from= and ?to= dates, both included."""
    dates = {}
    for key, name in (("start", "from"), ("end", "to")):
        if value := request.GET.get(name):
            try:
                dates[key] = serializers.DateField().to_internal_value(value)
            except serializers.ValidationError as error:
                raise ValidationError({name: error.detail})
    if len(dates) == 2 and dates["start"] > dates["end"]:
        raise ValidationError({"to": "The end date must not be before the start date."})
    return dates


def build(name, request):
    dates = period(request) if name in services.DATED else {}
    return services.REPORTS[name](request.user, **dates), dates


def report(name):
    return api_view(["GET"])(lambda request: Response({"report": name, "rows": build(name, request)[0]}))


@api_view(["GET"])
def stock_report(request, symbol):
    return Response({"report": "stock", "symbol": symbol.upper(),
                     "rows": services.trading_rows(request.user, symbol.upper())})


def export(writer):
    def handler(request):
        """?type=portfolio|trading|wallet|pnl|monthly"""
        name = request.GET.get("type", "portfolio")
        if name not in services.REPORTS:
            raise ValidationError({"type": f"Choose one of: {', '.join(services.REPORTS)}"})
        rows, dates = build(name, request)
        return writer(name, rows, request.user, **dates)
    return api_view(["GET"])(handler)


export_pdf = export(exports.to_pdf)
export_csv = export(exports.to_csv)
