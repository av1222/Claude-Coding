from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.coa.constants import AccountCodes
from apps.coa.models import Account

from .models import BankAccount


@receiver(post_save, sender=BankAccount)
def create_bank_ledger_account(sender, instance, created, **kwargs):
    if not created:
        return

    parent = Account.objects.get(code=AccountCodes.BANK)
    instance.ledger_account = Account.objects.create(
        code=f"{AccountCodes.BANK}-{instance.pk:05d}",
        name=instance.name,
        type=Account.AccountType.ASSET,
        parent=parent,
    )
    instance.save(update_fields=["ledger_account"])
