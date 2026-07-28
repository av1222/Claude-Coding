from django.contrib import admin

from .models import InventoryItem, StockMovement


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "unit", "qty_on_hand", "avg_cost", "reorder_level", "is_active")
    search_fields = ("sku", "name")
    readonly_fields = ("qty_on_hand", "avg_cost")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("item", "qty", "unit_cost", "movement_type", "created_at", "created_by")
    list_filter = ("movement_type",)
    readonly_fields = [f.name for f in StockMovement._meta.fields]

    def has_add_permission(self, request):
        # Movements are only ever created via services/inventory.py so
        # qty_on_hand/avg_cost stay consistent — no ad-hoc admin inserts.
        return False

    def has_change_permission(self, request, obj=None):
        return False
