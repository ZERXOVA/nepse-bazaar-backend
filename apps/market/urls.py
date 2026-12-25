from django.urls import path

from . import views

urlpatterns = [
    path("stocks/", views.stock_list),
    path("stocks/<path:symbol>/", views.stock_detail),
    path("status/", views.market_status),
    path("indices/", views.indices),
    path("sectors/", views.sectors),
    path("gainers/", views.gainers),
    path("gainer/", views.gainers),  # same as gainers/
    path("losers/", views.losers),
    path("summary/", views.summary),
    path("history/<path:symbol>/", views.history),
    path("ohlc/<path:symbol>/", views.ohlc),
    path("depth/", views.depth),
]
