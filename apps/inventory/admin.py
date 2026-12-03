from django.contrib import admin

from .models import StockAlert, StockLevel, StockMovement

admin.site.register([StockLevel, StockAlert])


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("created_at", "product", "movement_type", "quantity", "stock_after", "user")
    readonly_fields = [f.name for f in StockMovement._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
