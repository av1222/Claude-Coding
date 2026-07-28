"""
Atomic posting functions — the only place financial documents are allowed to
turn into ledger/stock entries. Posted JournalEntry rows are immutable; the
functions here either fully succeed (balanced, valid) or raise and roll back.
"""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.coa.models import Account, JournalEntry, JournalLine


class UnbalancedEntryError(Exception):
    pass


class PostingToGroupAccountError(Exception):
    pass


def _post_journal_entry(*, date, narration="", lines, source_type, source=None, created_by=None):
    """
    Shared core: validates debit == credit and non-zero total, locks the
    involved accounts, refuses to post to group/header accounts, then creates
    one immutable JournalEntry with its JournalLines. Callers (manual entries,
    purchase bills, sales invoices, payments) each pass their own source_type
    and source document so reports can trace a ledger line back to it.
    """
    if len(lines) < 2:
        raise UnbalancedEntryError("A journal entry needs at least two lines")

    total_debit = sum(Decimal(line.get("debit") or 0) for line in lines)
    total_credit = sum(Decimal(line.get("credit") or 0) for line in lines)
    if total_debit != total_credit:
        raise UnbalancedEntryError(f"Debits ({total_debit}) must equal credits ({total_credit})")
    if total_debit == 0:
        raise UnbalancedEntryError("Journal entry must have a non-zero amount")

    account_ids = [
        line["account"].pk if isinstance(line["account"], Account) else line["account"]
        for line in lines
    ]
    accounts_by_id = {
        acc.pk: acc for acc in Account.objects.select_for_update().filter(pk__in=account_ids)
    }
    for account_id in account_ids:
        account = accounts_by_id.get(account_id)
        if account is None:
            raise Account.DoesNotExist(f"Account {account_id} does not exist")
        if account.is_group:
            raise PostingToGroupAccountError(f"Cannot post directly to group account {account}")

    entry = JournalEntry(
        date=date,
        narration=narration,
        source_type=source_type,
        posted_at=timezone.now(),
        created_by=created_by,
    )
    if source is not None:
        entry.source = source
    entry.save()

    for line in lines:
        account = (
            line["account"]
            if isinstance(line["account"], Account)
            else accounts_by_id[line["account"]]
        )
        JournalLine.objects.create(
            entry=entry,
            account=account,
            party=line.get("party"),
            debit=Decimal(line.get("debit") or 0),
            credit=Decimal(line.get("credit") or 0),
            description=line.get("description", ""),
        )
    return entry


@transaction.atomic
def post_manual_journal_entry(*, date, narration="", lines, created_by=None):
    """
    lines: list of dicts, each with:
        account: Account instance or pk
        debit: Decimal (default 0)
        credit: Decimal (default 0)
        party: Party instance/pk or None
        description: str (optional)
    """
    return _post_journal_entry(
        date=date,
        narration=narration,
        lines=lines,
        source_type=JournalEntry.SourceType.MANUAL,
        created_by=created_by,
    )
