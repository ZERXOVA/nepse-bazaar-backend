from django.urls import path

from . import views

urlpatterns = [
    path("ipo/", views.ipo),
    path("dividends/", views.dividends),
    path("notices/", views.notices),
    path("disclosures/", views.disclosures),
]
