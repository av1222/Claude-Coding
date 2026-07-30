from decimal import Decimal

from django.conf import settings
from django.db import models


class PurchaseBill(models.Model):
    vendor = models.ForeignKey("parties.Party", on_delete=models.PROTECT, related_name="purchase_bills")
    bill_number = models.CharField(max_length=100, blank=True, help_text="Vendor's own bill/invoice number")
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    # Set once posted (immediately, on creation, by services/purchases.py) — a bill
    # with no journal_entry should never exist outside of that one atomic call.
    journal_entry = models.OneToOneField(
        "coa.JournalEntry", null=True, blank=True, on_delete=models.PROTECT, related_name="purchase_bill"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"PB#{self.pk} {self.vendor} {self.total_amount}"


class PurchaseBillLine(models.Model):
    bill = models.ForeignKey(PurchaseBill, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("inventory.InventoryItem", on_delete=models.PROTECT, related_name="+")
    qty = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))

    def __str__(self):
        return f"{self.item.name} x{self.qty} @ {self.unit_cost}"
