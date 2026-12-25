from django.urls import path

from . import views

urlpatterns = [
    path("", views.portfolio),
    path("holdings/", views.holding_list),
    path("holdings/<path:symbol>/", views.holding_detail),
    path("performance/", views.performance),
]
