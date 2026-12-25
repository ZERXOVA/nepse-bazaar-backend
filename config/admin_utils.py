from unfold.admin import ModelAdmin


class ReadOnlyAdmin(ModelAdmin):
    """Money records can be viewed but never changed by hand, so balances stay correct."""

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
