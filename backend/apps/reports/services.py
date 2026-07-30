"""Read-only report queries over the ledger core. No app-specific model state —
these just query JournalLine/Account and are the only place report math lives,
so Phase 6 (P&L, Balance Sheet) extends this module rather than duplicating logic.
"""

from datetime import date as date_cls
from decimal import Decimal

from apps.coa.models import Account, JournalLine
from apps.inventory.models import InventoryItem
from apps.parties.models import Party
from apps.purchases.models import PurchaseBill
from apps.sales.models import SalesInvoice
from services.payments import get_allocated_amount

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


def stock_valuation():
    """Current stock-on-hand valuation per item, at each item's running avg_cost."""
    items = []
    total_value = Decimal("0.00")
    for item in InventoryItem.objects.filter(is_active=True).order_by("name"):
        value = item.qty_on_hand * item.avg_cost
        total_value += value
        items.append(
            {
                "id": item.pk,
                "name": item.name,
                "unit": item.unit,
                "qty_on_hand": item.qty_on_hand,
                "avg_cost": item.avg_cost,
                "selling_price": item.selling_price,
                "value": value,
            }
        )
    return {"items": items, "total_value": total_value}


def _age_bucket(days):
    if days <= 30:
        return "0-30"
    if days <= 60:
        return "31-60"
    if days <= 90:
        return "61-90"
    return "90+"


def aging_report(kind: str, as_of=None):
    """kind is 'receivable' (sales invoices) or 'payable' (purchase bills).
    Only documents with outstanding > 0 (total minus allocated payments) appear."""
    as_of = as_of or date_cls.today()
    model = SalesInvoice if kind == "receivable" else PurchaseBill
    party_field = "customer" if kind == "receivable" else "vendor"

    rows = []
    buckets = {"0-30": Decimal("0.00"), "31-60": Decimal("0.00"), "61-90": Decimal("0.00"), "90+": Decimal("0.00")}
    total_outstanding = Decimal("0.00")

    for document in model.objects.select_related(party_field).all():
        allocated = get_allocated_amount(document)
        outstanding = document.total_amount - allocated
        if outstanding <= 0:
            continue
        due = document.due_date or document.date
        age_days = (as_of - due).days
        bucket = _age_bucket(max(age_days, 0))
        buckets[bucket] += outstanding
        total_outstanding += outstanding
        rows.append(
            {
                "id": document.pk,
                "number": document.bill_number if kind == "payable" else document.invoice_number,
                "party": getattr(document, party_field).name,
                "date": document.date,
                "due_date": due,
                "total_amount": document.total_amount,
                "outstanding": outstanding,
                "age_days": age_days,
                "bucket": bucket,
            }
        )

    rows.sort(key=lambda r: r["age_days"], reverse=True)
    return {"as_of": as_of, "rows": rows, "buckets": buckets, "total_outstanding": total_outstanding}


def _account_balances(date_from=None, date_to=None):
    """{account_id: (total_debit, total_credit)} over posted lines in range."""
    from django.db.models import Sum

    qs = JournalLine.objects.filter(entry__posted_at__isnull=False)
    if date_from is not None:
        qs = qs.filter(entry__date__gte=date_from)
    if date_to is not None:
        qs = qs.filter(entry__date__lte=date_to)
    qs = qs.values("account_id").annotate(debit=Sum("debit"), credit=Sum("credit"))
    return {
        row["account_id"]: (row["debit"] or Decimal("0.00"), row["credit"] or Decimal("0.00"))
        for row in qs
    }


def party_balances(as_of=None):
    """True current AR/AP balance per party, straight from the ledger — not
    from SalesInvoice/PurchaseBill records like aging_report(). Matters
    because a party's balance can come from opening-balance journal entries,
    manual journals, or payments with no invoice/bill behind them at all
    (e.g. every migrated Hawks Fintech party's opening balance) — aging_report
    would show nothing for those even though real money is owed. This is the
    authoritative "who owes what" view; aging_report adds bucketing on top
    for parties that do have real invoices/bills.
    """
    balances = _account_balances(date_to=as_of)
    rows = []
    total_receivable = total_payable = Decimal("0.00")

    for party in Party.objects.select_related("ar_account", "ap_account").filter(is_active=True):
        ar_debit, ar_credit = balances.get(party.ar_account_id, (Decimal("0.00"), Decimal("0.00")))
        ap_debit, ap_credit = balances.get(party.ap_account_id, (Decimal("0.00"), Decimal("0.00")))
        ar_balance = ar_debit - ar_credit  # asset-normal: customer owes us
        ap_balance = ap_credit - ap_debit  # liability-normal: we owe vendor

        if ar_balance == 0 and ap_balance == 0:
            continue

        total_receivable += ar_balance
        total_payable += ap_balance
        rows.append(
            {
                "party_id": party.pk,
                "name": party.name,
                "party_type": party.party_type,
                "receivable": ar_balance,
                "payable": ap_balance,
                "net": ar_balance - ap_balance,
            }
        )

    rows.sort(key=lambda r: abs(r["net"]), reverse=True)
    return {
        "rows": rows,
        "total_receivable": total_receivable,
        "total_payable": total_payable,
    }


def profit_and_loss(date_from, date_to):
    """Income and Expense accounts only, over [date_from, date_to] — accounting
    periods are never explicitly closed here, so this is always computed fresh
    over a range rather than relying on a stored retained-earnings balance."""
    balances = _account_balances(date_from=date_from, date_to=date_to)

    income_rows, expense_rows = [], []
    income_total = expense_total = Decimal("0.00")
    for account in Account.objects.filter(is_group=False, is_active=True).order_by("code"):
        debit, credit = balances.get(account.id, (Decimal("0.00"), Decimal("0.00")))
        if account.type == Account.AccountType.INCOME:
            amount = credit - debit
            if amount != 0:
                income_rows.append({"code": account.code, "name": account.name, "amount": amount})
                income_total += amount
        elif account.type == Account.AccountType.EXPENSE:
            amount = debit - credit
            if amount != 0:
                expense_rows.append({"code": account.code, "name": account.name, "amount": amount})
                expense_total += amount

    return {
        "date_from": date_from,
        "date_to": date_to,
        "income": income_rows,
        "income_total": income_total,
        "expenses": expense_rows,
        "expense_total": expense_total,
        "net_profit": income_total - expense_total,
    }


def balance_sheet(as_of=None):
    """Assets vs. Liabilities + Equity + retained earnings (cumulative net
    profit to date, since income/expense accounts are never closed out).
    Assets should always equal Liabilities + Equity + retained earnings —
    `balanced` is a built-in correctness check on the ledger itself."""
    as_of = as_of or date_cls.today()
    balances = _account_balances(date_to=as_of)

    assets, liabilities, equity = [], [], []
    assets_total = liabilities_total = equity_total = Decimal("0.00")
    income_total = expense_total = Decimal("0.00")

    for account in Account.objects.filter(is_group=False, is_active=True).order_by("code"):
        debit, credit = balances.get(account.id, (Decimal("0.00"), Decimal("0.00")))
        if account.type == Account.AccountType.ASSET:
            amount = debit - credit
            if amount != 0:
                assets.append({"code": account.code, "name": account.name, "amount": amount})
                assets_total += amount
        elif account.type == Account.AccountType.LIABILITY:
            amount = credit - debit
            if amount != 0:
                liabilities.append({"code": account.code, "name": account.name, "amount": amount})
                liabilities_total += amount
        elif account.type == Account.AccountType.EQUITY:
            amount = credit - debit
            if amount != 0:
                equity.append({"code": account.code, "name": account.name, "amount": amount})
                equity_total += amount
        elif account.type == Account.AccountType.INCOME:
            income_total += credit - debit
        elif account.type == Account.AccountType.EXPENSE:
            expense_total += debit - credit

    retained_earnings = income_total - expense_total
    total_liabilities_and_equity = liabilities_total + equity_total + retained_earnings

    return {
        "as_of": as_of,
        "assets": assets,
        "assets_total": assets_total,
        "liabilities": liabilities,
        "liabilities_total": liabilities_total,
        "equity": equity,
        "equity_total": equity_total,
        "retained_earnings": retained_earnings,
        "total_liabilities_and_equity": total_liabilities_and_equity,
        "balanced": assets_total == total_liabilities_and_equity,
    }
