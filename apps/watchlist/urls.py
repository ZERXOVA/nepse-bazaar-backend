from django.urls import path

from . import views

urlpatterns = [path("", views.watchlist), path("<path:symbol>/", views.watchlist_item)]
