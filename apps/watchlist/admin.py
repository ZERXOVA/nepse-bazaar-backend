from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import WatchlistItem


@admin.register(WatchlistItem)
class WatchlistAdmin(ModelAdmin):
    list_display = ["user", "symbol", "created_at"]
    search_fields = ["symbol", "user__username"]
