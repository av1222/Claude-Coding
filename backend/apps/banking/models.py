from django.db import models


class BankAccount(models.Model):
    name = models.CharField(max_length=255, help_text="e.g. HDFC Current A/C")
    account_number = models.CharField(max_length=40, blank=True)
    bank_name = models.CharField(max_length=255, blank=True)
    ifsc = models.CharField(max_length=20, blank=True)

    ledger_account = models.OneToOneField(
        "coa.Account", null=True, blank=True, on_delete=models.PROTECT, related_name="bank_account"
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
