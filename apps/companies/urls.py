from django.urls import path

from . import views

urlpatterns = [
    path("", views.company_list),
    path("<path:symbol>/financials/", views.financials),  # must come first
    path("<path:symbol>/", views.company_detail),
]
