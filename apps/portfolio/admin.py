from django.contrib import admin

from config.admin_utils import ReadOnlyAdmin

from .models import Holding


@admin.register(Holding)
class HoldingAdmin(ReadOnlyAdmin):
    list_display = ["user", "symbol", "quantity", "reserved_quantity", "total_cost"]
    search_fields = ["symbol", "user__username"]
    list_filter = ["symbol"]
