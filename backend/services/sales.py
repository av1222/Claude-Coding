"""Posts a sales invoice: debits the customer's Accounts Receivable ledger,
credits Sales Income (+ GST Output Tax if any), and simultaneously recognizes
COGS at each item's current avg_cost while reducing stock — all atomically."""

from decimal import Decimal

from django.db import transaction

from apps.coa.constants import AccountCodes
from apps.coa.models import Account, JournalEntry
from apps.sales.models import SalesInvoice, SalesInvoiceLine
from services.inventory import record_stock_movement
from services.posting import _post_journal_entry


@transaction.atomic
def post_sales_invoice(*, customer, date, lines, invoice_number="", due_date=None, created_by=None):
    """
    lines: list of dicts: {item, qty, unit_price, tax_rate (default 0)}
    Raises InsufficientStockError (from services.inventory) if any line would
    take an item's stock negative — the whole invoice rolls back in that case.
    """
    if not lines:
        raise ValueError("A sales invoice needs at least one line")

    subtotal = Decimal("0.00")
    tax_total = Decimal("0.00")
    for line in lines:
        line_amount = Decimal(line["qty"]) * Decimal(line["unit_price"])
        subtotal += line_amount
        tax_total += line_amount * Decimal(line.get("tax_rate") or 0) / Decimal("100")
    total = subtotal + tax_total

    invoice = SalesInvoice.objects.create(
        customer=customer,
        invoice_number=None,
        date=date,
        due_date=due_date,
        subtotal=subtotal,
        tax_amount=tax_total,
        total_amount=total,
        created_by=created_by,
    )
    # Number after the pk exists so it's guaranteed unique/gapless-by-id, rather
    # than racing another concurrent invoice for a peeked-ahead sequence number.
    invoice.invoice_number = invoice_number or f"INV-{invoice.pk:05d}"
    invoice.save(update_fields=["invoice_number"])

    cogs_total = Decimal("0.00")
    for line in lines:
        qty = Decimal(line["qty"])
        movement = record_stock_movement(
            item=line["item"],
            qty=-qty,
            movement_type="sale",
            note=f"Sales invoice {invoice.invoice_number}",
            created_by=created_by,
            source=invoice,
        )
        line_cost = qty * movement.unit_cost
        cogs_total += line_cost
        SalesInvoiceLine.objects.create(
            invoice=invoice,
            item=line["item"],
            qty=qty,
            unit_price=line["unit_price"],
            tax_rate=line.get("tax_rate") or 0,
            unit_cost=movement.unit_cost,
        )

    invoice.cogs_amount = cogs_total
    invoice.save(update_fields=["cogs_amount"])

    sales_income_account = Account.objects.get(code=AccountCodes.SALES_INCOME)
    inventory_account = Account.objects.get(code=AccountCodes.INVENTORY_ASSET)
    cogs_account = Account.objects.get(code=AccountCodes.COGS)

    je_lines = [
        {"account": customer.ar_account, "debit": total, "credit": 0, "party": customer,
         "description": f"Sales invoice {invoice.invoice_number}"},
        {"account": sales_income_account, "debit": 0, "credit": subtotal,
         "description": f"Sales invoice {invoice.invoice_number}"},
    ]
    if tax_total > 0:
        gst_output_account = Account.objects.get(code=AccountCodes.GST_OUTPUT_TAX)
        je_lines.append(
            {"account": gst_output_account, "debit": 0, "credit": tax_total,
             "description": f"Sales invoice {invoice.invoice_number} GST output"}
        )
    if cogs_total > 0:
        je_lines.append(
            {"account": cogs_account, "debit": cogs_total, "credit": 0,
             "description": f"COGS for {invoice.invoice_number}"}
        )
        je_lines.append(
            {"account": inventory_account, "debit": 0, "credit": cogs_total,
             "description": f"COGS for {invoice.invoice_number}"}
        )

    entry = _post_journal_entry(
        date=date,
        narration=f"Sales invoice {invoice.invoice_number} — {customer.name}",
        lines=je_lines,
        source_type=JournalEntry.SourceType.SALES_INVOICE,
        source=invoice,
        created_by=created_by,
    )
    invoice.journal_entry = entry
    invoice.save(update_fields=["journal_entry"])

    return invoice
