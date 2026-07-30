from decimal import Decimal

from django.conf import settings
from django.db import models


class SalesInvoice(models.Model):
    customer = models.ForeignKey("parties.Party", on_delete=models.PROTECT, related_name="sales_invoices")
    # null (not just blank) so the brief create-then-number window (see
    # services/sales.py) never collides with another concurrent invoice under
    # the unique constraint — SQL treats each NULL as distinct, unlike "".
    invoice_number = models.CharField(max_length=100, unique=True, null=True, blank=True)
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    cogs_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    # Set once posted (immediately, on creation, by services/sales.py).
    journal_entry = models.OneToOneField(
        "coa.JournalEntry", null=True, blank=True, on_delete=models.PROTECT, related_name="sales_invoice"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.invoice_number} {self.customer} {self.total_amount}"


class SalesInvoiceLine(models.Model):
    invoice = models.ForeignKey(SalesInvoice, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("inventory.InventoryItem", on_delete=models.PROTECT, related_name="+")
    qty = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00"),
        help_text="Item avg_cost captured at time of sale, for COGS/margin reporting",
    )

    def __str__(self):
        return f"{self.item.name} x{self.qty} @ {self.unit_price}"
