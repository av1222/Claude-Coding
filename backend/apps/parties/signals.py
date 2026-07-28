from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.coa.constants import AccountCodes
from apps.coa.models import Account

from .models import Party


@receiver(post_save, sender=Party)
def create_party_ledger_accounts(sender, instance, created, **kwargs):
    if not created:
        return

    ar_parent = Account.objects.get(code=AccountCodes.ACCOUNTS_RECEIVABLE)
    ap_parent = Account.objects.get(code=AccountCodes.ACCOUNTS_PAYABLE)

    instance.ar_account = Account.objects.create(
        code=f"{AccountCodes.ACCOUNTS_RECEIVABLE}-{instance.pk:05d}",
        name=f"{instance.name} (AR)",
        type=Account.AccountType.ASSET,
        parent=ar_parent,
    )
    instance.ap_account = Account.objects.create(
        code=f"{AccountCodes.ACCOUNTS_PAYABLE}-{instance.pk:05d}",
        name=f"{instance.name} (AP)",
        type=Account.AccountType.LIABILITY,
        parent=ap_parent,
    )
    instance.save(update_fields=["ar_account", "ap_account"])
