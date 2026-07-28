"""Posts a receipt (from a customer) or payment (to a vendor): moves money
between a bank/cash ledger account and the party's AR/AP ledger, optionally
allocating the amount against specific invoices/bills."""

from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Sum

from apps.coa.models import JournalEntry
from apps.payments.models import Payment, PaymentAllocation
from services.posting import _post_journal_entry


class OverAllocationError(Exception):
    pass


@transaction.atomic
def post_payment(
    *,
    direction,
    party,
    bank_account,
    amount,
    date,
    method=Payment.Method.BANK_TRANSFER,
    reference="",
    allocations=None,
    created_by=None,
):
    """
    allocations: optional list of dicts {target: SalesInvoice|PurchaseBill instance, amount: Decimal}.
    Unallocated remainder (amount - sum(allocations)) sits as an on-account
    advance against the party's AR/AP ledger — still a valid, common case.
    """
    amount = Decimal(amount)
    if amount <= 0:
        raise ValueError("Payment amount must be positive")

    allocations = allocations or []
    allocated_total = sum(Decimal(a["amount"]) for a in allocations)
    if allocated_total > amount:
        raise OverAllocationError(
            f"Allocated total ({allocated_total}) exceeds payment amount ({amount})"
        )

    payment = Payment.objects.create(
        direction=direction,
        party=party,
        bank_account=bank_account,
        amount=amount,
        date=date,
        method=method,
        reference=reference,
        created_by=created_by,
    )

    party_account = party.ar_account if direction == Payment.Direction.IN else party.ap_account
    if direction == Payment.Direction.IN:
        je_lines = [
            {"account": bank_account.ledger_account, "debit": amount, "credit": 0,
             "description": f"Receipt from {party.name}"},
            {"account": party_account, "debit": 0, "credit": amount, "party": party,
             "description": f"Receipt from {party.name}"},
        ]
    else:
        je_lines = [
            {"account": party_account, "debit": amount, "credit": 0, "party": party,
             "description": f"Payment to {party.name}"},
            {"account": bank_account.ledger_account, "debit": 0, "credit": amount,
             "description": f"Payment to {party.name}"},
        ]

    entry = _post_journal_entry(
        date=date,
        narration=f"{payment.get_direction_display()} {amount} — {party.name}",
        lines=je_lines,
        source_type=JournalEntry.SourceType.PAYMENT,
        source=payment,
        created_by=created_by,
    )
    payment.journal_entry = entry
    payment.save(update_fields=["journal_entry"])

    for allocation in allocations:
        target = allocation["target"]
        PaymentAllocation.objects.create(
            payment=payment,
            content_type=ContentType.objects.get_for_model(target),
            object_id=target.pk,
            allocated_amount=Decimal(allocation["amount"]),
        )

    return payment


def get_allocated_amount(document):
    content_type = ContentType.objects.get_for_model(document)
    total = PaymentAllocation.objects.filter(
        content_type=content_type, object_id=document.pk
    ).aggregate(total=Sum("allocated_amount"))["total"]
    return total or Decimal("0.00")
