from django.db import models


class Party(models.Model):
    class PartyType(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        VENDOR = "vendor", "Vendor"
        BOTH = "both", "Both"

    name = models.CharField(max_length=255)
    party_type = models.CharField(
        max_length=10, choices=PartyType.choices, default=PartyType.CUSTOMER
    )
    gstin = models.CharField(max_length=15, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    # Every party gets both ledgers regardless of type: a customer-only party's AP
    # ledger simply stays unused, which avoids a schema change if their type later
    # switches to vendor/both (e.g. they start supplying as well as buying).
    ar_account = models.OneToOneField(
        "coa.Account", null=True, blank=True, on_delete=models.PROTECT, related_name="ar_party"
    )
    ap_account = models.OneToOneField(
        "coa.Account", null=True, blank=True, on_delete=models.PROTECT, related_name="ap_party"
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Parties"

    def __str__(self):
        return self.name
