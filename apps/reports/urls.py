from django.urls import path

from . import views

urlpatterns = [
    *[path(f"{name}/", views.report(name)) for name in ("portfolio", "trading", "pnl", "wallet", "monthly")],
    path("stocks/<path:symbol>/", views.stock_report),
    path("export/pdf/", views.export_pdf),
    path("export/csv/", views.export_csv),
]
