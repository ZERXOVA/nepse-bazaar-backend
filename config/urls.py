from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

admin.site.site_header = admin.site.site_title = "NEPSE Trading Administration"


def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/market/", include("apps.market.urls")),
    path("api/companies/", include("apps.companies.urls")),
    path("api/", include("apps.announcements.urls")),
    path("api/wallet/", include("apps.wallet.urls")),
    path("api/trading/", include("apps.trading.urls")),
    path("api/portfolio/", include("apps.portfolio.urls")),
    path("api/watchlist/", include("apps.watchlist.urls")),
    path("api/analytics/", include("apps.analytics.urls")),
    path("api/reports/", include("apps.reports.urls")),
    path("api/predictions/", include("apps.predictions.urls")),
]
