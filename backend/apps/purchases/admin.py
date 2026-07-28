from django.contrib import admin

from .models import PurchaseBill, PurchaseBillLine


class PurchaseBillLineInline(admin.TabularInline):
    model = PurchaseBillLine
    extra = 0


@admin.register(PurchaseBill)
class PurchaseBillAdmin(admin.ModelAdmin):
    list_display = ("id", "vendor", "date", "bill_number", "total_amount", "journal_entry")
    readonly_fields = ("subtotal", "tax_amount", "total_amount", "journal_entry", "created_by", "created_at")
    inlines = [PurchaseBillLineInline]

    def has_add_permission(self, request):
        # Bills are only ever created via services/purchases.py (post_purchase_bill)
        # so ledger + stock stay consistent — no ad-hoc admin inserts.
        return False

    def has_change_permission(self, request, obj=None):
        return False
