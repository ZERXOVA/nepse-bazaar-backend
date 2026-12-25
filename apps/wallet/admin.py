from django.contrib import admin

from config.admin_utils import ReadOnlyAdmin

from .models import Wallet, WalletTransaction


@admin.register(Wallet)
class WalletAdmin(ReadOnlyAdmin):
    list_display = ["user", "balance", "reserved", "available", "simulate_charges"]
    list_filter = ["simulate_charges"]
    search_fields = ["user__username"]


@admin.register(WalletTransaction)
class TransactionAdmin(ReadOnlyAdmin):
    list_display = ["wallet", "type", "amount", "balance_after", "created_at"]
    list_filter = ["type", "created_at"]
    search_fields = ["wallet__user__username"]
