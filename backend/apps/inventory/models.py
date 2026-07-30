from decimal import Decimal

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class InventoryItem(models.Model):
    # Not shown in the UI (this business doesn't use SKUs) but kept as an
    # internal unique identifier — auto-generated on save if left blank, so
    # existing code that leans on it (movement notes, uniqueness) still works.
    # null (not blank string) so multiple auto-pending rows never collide on
    # the unique constraint — see SalesInvoice.invoice_number for the same pattern.
    sku = models.CharField(max_length=64, unique=True, null=True, blank=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    generation = models.CharField(max_length=50, blank=True, help_text="e.g. 10th Gen")
    cpu = models.CharField(max_length=50, blank=True, help_text="e.g. i5, i7, Ryzen 5")
    config = models.CharField(max_length=255, blank=True, help_text="e.g. 8GB RAM / 256GB SSD")
    unit = models.CharField(max_length=20, default="pcs")
    reorder_level = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))

    # User-set list/selling price — distinct from avg_cost (below), which is
    # the auto-computed cost basis and must never be hand-edited.
    selling_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    # Maintained by services/inventory.py on every movement — never edited directly,
    # so reads (stock lists, sales pricing) don't need to replay all movements.
    qty_on_hand = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    avg_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        super().save(*args, **kwargs)
        if is_new and not self.sku:
            self.sku = f"ITEM-{self.pk:05d}"
            super().save(update_fields=["sku"])

    def __str__(self):
        return self.name


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        OPENING = "opening", "Opening Stock"
        PURCHASE = "purchase", "Purchase"
        SALE = "sale", "Sale"
        ADJUSTMENT = "adjustment", "Adjustment"
        SHEET_IMPORT = "sheet_import", "Sheet Import"

    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="movements")
    qty = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=2)
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)

    content_type = models.ForeignKey(
        ContentType, null=True, blank=True, on_delete=models.SET_NULL
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    source = GenericForeignKey("content_type", "object_id")

    note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.item.name} {self.qty} @ {self.unit_cost} ({self.movement_type})"
