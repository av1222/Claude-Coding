"""Read-only report queries over the ledger core. No app-specific model state —
these just query JournalLine/Account and are the only place report math lives,
so Phase 6 (P&L, Balance Sheet) extends this module rather than duplicating logic.
"""

from decimal import Decimal

from apps.coa.models import Account, JournalLine

# Accounts of these types grow with a debit; liability/equity/income grow with a credit.
DEBIT_NORMAL_TYPES = {Account.AccountType.ASSET, Account.AccountType.EXPENSE}


def ledger_statement(account: Account, date_from=None, date_to=None):
    """Returns {opening_balance, lines: [...with running_balance...], closing_balance}."""
    is_debit_normal = account.type in DEBIT_NORMAL_TYPES

    qs = JournalLine.objects.filter(account=account, entry__posted_at__isnull=False)

    opening_balance = Decimal("0.00")
    if date_from is not None:
        prior = qs.filter(entry__date__lt=date_from)
        prior_debit = sum((l.debit for l in prior), Decimal("0.00"))
        prior_credit = sum((l.credit for l in prior), Decimal("0.00"))
        opening_balance = (
            prior_debit - prior_credit if is_debit_normal else prior_credit - prior_debit
        )
        qs = qs.filter(entry__date__gte=date_from)
    if date_to is not None:
        qs = qs.filter(entry__date__lte=date_to)

    qs = qs.select_related("entry", "party").order_by("entry__date", "entry__id", "id")

    running = opening_balance
    lines = []
    for line in qs:
        delta = line.debit - line.credit if is_debit_normal else line.credit - line.debit
        running += delta
        lines.append(
            {
                "date": line.entry.date,
                "narration": line.entry.narration,
                "party": line.party.name if line.party else None,
                "debit": line.debit,
                "credit": line.credit,
                "running_balance": running,
            }
        )

    return {
        "account": {"id": account.pk, "code": account.code, "name": account.name},
        "opening_balance": opening_balance,
        "lines": lines,
        "closing_balance": running,
    }
