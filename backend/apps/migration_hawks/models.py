from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class HawksImportRun(models.Model):
    """Audit trail for a Hawks Fintech data migration run — dry-run or real.
    Mirrors ImportBatch's role for the Sheets sync: nothing about a migration
    happens without one of these recording what was done."""

    class Kind(models.TextChoices):
        CHART_OF_ACCOUNTS = "coa", "Chart of Accounts"
        PARTIES = "parties", "Parties (opening balances)"
        INVENTORY = "inventory", "Inventory (opening stock)"
        TRANSACTIONS = "transactions", "Transaction history"

    kind = models.CharField(max_length=20, choices=Kind.choices)
    source_file = models.CharField(max_length=255, help_text="Filename of the export processed")
    dry_run = models.BooleanField(default=True)
    row_count = models.PositiveIntegerField(default=0)
    imported_count = models.PositiveIntegerField(default=0)
    detail = models.JSONField(default=list, blank=True, encoder=DjangoJSONEncoder)
    error = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"HawksImportRun#{self.pk} {self.kind} ({'dry-run' if self.dry_run else 'applied'})"
