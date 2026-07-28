from django.contrib import admin

from .models import SalesInvoice, SalesInvoiceLine


class SalesInvoiceLineInline(admin.TabularInline):
    model = SalesInvoiceLine
    extra = 0


@admin.register(SalesInvoice)
class SalesInvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "customer", "date", "total_amount", "journal_entry")
    readonly_fields = (
        "subtotal", "tax_amount", "total_amount", "cogs_amount",
        "journal_entry", "created_by", "created_at",
    )
    inlines = [SalesInvoiceLineInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
