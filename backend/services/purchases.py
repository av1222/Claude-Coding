"""Posts a purchase bill: debits Inventory (+ GST Input Tax if any), credits the
vendor's Accounts Payable ledger, and records a positive stock movement per
line — all atomically, reusing the same building blocks manual entries use."""

from decimal import Decimal

from django.db import transaction

from apps.coa.constants import AccountCodes
from apps.coa.models import Account, JournalEntry
from apps.purchases.models import PurchaseBill, PurchaseBillLine
from services.inventory import record_stock_movement
from services.posting import _post_journal_entry


@transaction.atomic
def post_purchase_bill(*, vendor, date, lines, bill_number="", due_date=None, created_by=None):
    """
    lines: list of dicts: {item, qty, unit_cost, tax_rate (default 0)}
    """
    if not lines:
        raise ValueError("A purchase bill needs at least one line")

    subtotal = Decimal("0.00")
    tax_total = Decimal("0.00")
    for line in lines:
        line_amount = Decimal(line["qty"]) * Decimal(line["unit_cost"])
        subtotal += line_amount
        tax_total += line_amount * Decimal(line.get("tax_rate") or 0) / Decimal("100")
    total = subtotal + tax_total

    bill = PurchaseBill.objects.create(
        vendor=vendor,
        bill_number=bill_number,
        date=date,
        due_date=due_date,
        subtotal=subtotal,
        tax_amount=tax_total,
        total_amount=total,
        created_by=created_by,
    )
    for line in lines:
        PurchaseBillLine.objects.create(
            bill=bill,
            item=line["item"],
            qty=line["qty"],
            unit_cost=line["unit_cost"],
            tax_rate=line.get("tax_rate") or 0,
        )

    inventory_account = Account.objects.get(code=AccountCodes.INVENTORY_ASSET)
    je_lines = [
        {"account": inventory_account, "debit": subtotal, "credit": 0,
         "description": f"Purchase bill #{bill.pk}"},
    ]
    if tax_total > 0:
        gst_input_account = Account.objects.get(code=AccountCodes.GST_INPUT_TAX)
        je_lines.append(
            {"account": gst_input_account, "debit": tax_total, "credit": 0,
             "description": f"Purchase bill #{bill.pk} GST input"}
        )
    je_lines.append(
        {"account": vendor.ap_account, "debit": 0, "credit": total, "party": vendor,
         "description": f"Purchase bill #{bill.pk}"}
    )

    entry = _post_journal_entry(
        date=date,
        narration=f"Purchase bill #{bill.pk} — {vendor.name}" + (f" ({bill_number})" if bill_number else ""),
        lines=je_lines,
        source_type=JournalEntry.SourceType.PURCHASE_BILL,
        source=bill,
        created_by=created_by,
    )
    bill.journal_entry = entry
    bill.save(update_fields=["journal_entry"])

    for line in lines:
        record_stock_movement(
            item=line["item"],
            qty=Decimal(line["qty"]),
            unit_cost=Decimal(line["unit_cost"]),
            movement_type="purchase",
            note=f"Purchase bill #{bill.pk}",
            created_by=created_by,
            source=bill,
        )

    return bill
