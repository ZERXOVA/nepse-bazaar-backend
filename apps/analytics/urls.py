from django.urls import path

from . import views

urlpatterns = [
    path("overview/", views.overview),
    path("performance/", views.performance),
    path("allocation/", views.allocation),
    path("risk/", views.risk),
    path("stocks/", views.stocks),
    path("trading-behaviour/", views.behaviour),
]
