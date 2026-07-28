from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class ImportBatch(models.Model):
    """Audit trail for every Sheets bulk-import run — who, when, how many rows,
    and the outcome. Nothing about stock changes without one of these existing."""

    class Status(models.TextChoices):
        PREVIEWED = "previewed", "Previewed (not applied)"
        APPLIED = "applied", "Applied"
        FAILED = "failed", "Failed"

    status = models.CharField(max_length=20, choices=Status.choices)
    row_count = models.PositiveIntegerField(default=0)
    changed_count = models.PositiveIntegerField(default=0)
    detail = models.JSONField(
        default=list, blank=True, encoder=DjangoJSONEncoder,
        help_text="Per-row diff/result detail",
    )
    error = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"ImportBatch#{self.pk} {self.status} ({self.changed_count} changed)"
