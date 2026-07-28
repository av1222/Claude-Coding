from django.core.management.base import BaseCommand

from apps.coa.constants import AccountCodes
from apps.coa.models import Account

# (code, name, type, parent_code, is_group)
DEFAULT_ACCOUNTS = [
    (AccountCodes.ASSETS, "Assets", Account.AccountType.ASSET, None, True),
    (AccountCodes.BANK, "Bank", Account.AccountType.ASSET, AccountCodes.ASSETS, True),
    (AccountCodes.CASH, "Cash", Account.AccountType.ASSET, AccountCodes.ASSETS, False),
    (
        AccountCodes.ACCOUNTS_RECEIVABLE,
        "Accounts Receivable",
        Account.AccountType.ASSET,
        AccountCodes.ASSETS,
        True,
    ),
    (
        AccountCodes.INVENTORY_ASSET,
        "Inventory",
        Account.AccountType.ASSET,
        AccountCodes.ASSETS,
        False,
    ),
    (
        AccountCodes.GST_INPUT_TAX,
        "GST Input Tax",
        Account.AccountType.ASSET,
        AccountCodes.ASSETS,
        False,
    ),
    (AccountCodes.LIABILITIES, "Liabilities", Account.AccountType.LIABILITY, None, True),
    (
        AccountCodes.ACCOUNTS_PAYABLE,
        "Accounts Payable",
        Account.AccountType.LIABILITY,
        AccountCodes.LIABILITIES,
        True,
    ),
    (
        AccountCodes.GST_OUTPUT_TAX,
        "GST Output Tax",
        Account.AccountType.LIABILITY,
        AccountCodes.LIABILITIES,
        False,
    ),
    (AccountCodes.EQUITY, "Equity", Account.AccountType.EQUITY, None, True),
    (
        AccountCodes.OWNER_EQUITY,
        "Owner's Equity",
        Account.AccountType.EQUITY,
        AccountCodes.EQUITY,
        False,
    ),
    (AccountCodes.INCOME, "Income", Account.AccountType.INCOME, None, True),
    (
        AccountCodes.SALES_INCOME,
        "Sales Income",
        Account.AccountType.INCOME,
        AccountCodes.INCOME,
        False,
    ),
    (AccountCodes.EXPENSES, "Expenses", Account.AccountType.EXPENSE, None, True),
    (AccountCodes.COGS, "Cost of Goods Sold", Account.AccountType.EXPENSE, AccountCodes.EXPENSES, False),
]


class Command(BaseCommand):
    help = "Idempotently creates the default chart-of-accounts skeleton other modules rely on."

    def handle(self, *args, **options):
        created_count = 0
        for code, name, type_, parent_code, is_group in DEFAULT_ACCOUNTS:
            parent = Account.objects.get(code=parent_code) if parent_code else None
            account, created = Account.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "type": type_,
                    "parent": parent,
                    "is_group": is_group,
                },
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"Created {account}"))
            else:
                self.stdout.write(f"Already exists: {account}")

        self.stdout.write(self.style.SUCCESS(f"Done. {created_count} account(s) created."))
