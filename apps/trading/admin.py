from django.contrib import admin

from config.admin_utils import ReadOnlyAdmin

from .models import Order, OrderHistory, Trade


@admin.register(Order)
class OrderAdmin(ReadOnlyAdmin):
    list_display = ["id", "user", "symbol", "side", "order_type", "quantity", "limit_price", "status", "created_at"]
    list_filter = ["status", "side", "order_type"]
    search_fields = ["symbol", "user__username"]


@admin.register(Trade)
class TradeAdmin(ReadOnlyAdmin):
    list_display = ["order", "price", "quantity", "total_charges", "net_amount", "realized_pnl", "executed_at"]
    list_filter = ["executed_at"]
    search_fields = ["order__symbol", "order__user__username"]


@admin.register(OrderHistory)
class OrderHistoryAdmin(ReadOnlyAdmin):
    list_display = ["order", "action", "details", "created_at"]
    list_filter = ["action"]
    search_fields = ["order__symbol", "details"]
