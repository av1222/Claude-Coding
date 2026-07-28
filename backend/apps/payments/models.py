from decimal import Decimal

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class Payment(models.Model):
    class Direction(models.TextChoices):
        IN = "in", "Receipt (in)"
        OUT = "out", "Payment (out)"

    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"
        CHEQUE = "cheque", "Cheque"
        UPI = "upi", "UPI"
        OTHER = "other", "Other"

    direction = models.CharField(max_length=3, choices=Direction.choices)
    party = models.ForeignKey("parties.Party", on_delete=models.PROTECT, related_name="payments")
    bank_account = models.ForeignKey(
        "banking.BankAccount", on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    date = models.DateField()
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.BANK_TRANSFER)
    reference = models.CharField(max_length=100, blank=True, help_text="Cheque no. / UTR / UPI ref")

    # Set once posted (immediately, on creation, by services/payments.py).
    journal_entry = models.OneToOneField(
        "coa.JournalEntry", null=True, blank=True, on_delete=models.PROTECT, related_name="payment"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.get_direction_display()} {self.amount} — {self.party}"


class PaymentAllocation(models.Model):
    """Links a Payment to the SalesInvoice/PurchaseBill it (fully or partially)
    settles. A payment with no allocations is an on-account advance."""

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="allocations")
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT)
    object_id = models.PositiveIntegerField()
    target = GenericForeignKey("content_type", "object_id")
    allocated_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    def __str__(self):
        return f"{self.payment} -> {self.target} : {self.allocated_amount}"
