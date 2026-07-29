"""
Hawks Fintech data migration.

Reads the two real exports the user provided (Master.xlsx, Voucher.xlsx —
Hawks Fintech's actual export format, confirmed from a live sample) and
imports:
  Master.xlsx: Ledgers, Parties, Payment Types (bank accounts), Products
  Voucher.xlsx "Transaction" sheet: Opening Balance, Purchase, Sale, Sale
    Return, Payment-In, Payment-Out, Journal vouchers (Sale Order and
    Challan In/Out are informational documents with no ledger/stock impact
    in standard accounting and are intentionally skipped — counted, not
    silently dropped).

Runs as a DRY RUN by default: everything is computed and reported, then the
whole transaction is rolled back. Pass --apply to actually commit. Always
review the dry-run summary (and cross-check the resulting Balance Sheet against
a real reconciled trial balance from Hawks Fintech) before applying to a
production database.
"""

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

import openpyxl
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.banking.models import BankAccount
from apps.coa.constants import AccountCodes
from apps.coa.models import Account
from apps.inventory.models import InventoryItem
from apps.migration_hawks.models import HawksImportRun
from apps.parties.models import Party
from apps.reports.services import balance_sheet
from services.inventory import InsufficientStockError, record_stock_movement
from services.payments import post_payment
from services.posting import UnbalancedEntryError, _post_journal_entry
from services.purchases import post_purchase_bill
from services.sales import post_sales_invoice

OPENING_BALANCE_EQUITY_CODE = "3100-OB"

MASTER_GROUP_TYPE_MAP = {
    "LIABILITIES": Account.AccountType.LIABILITY,
    "ASSETS": Account.AccountType.ASSET,
    "EXPENSE": Account.AccountType.EXPENSE,
    "INCOME": Account.AccountType.INCOME,
}
# Hawks Fintech (Tally-style) has no separate Equity primary group — Capital
# Account nests under Liabilities. Our chart of accounts has a real Equity
# type, which is the more correct home for it.
EQUITY_GROUPS = {"Capital Account", "Reserves & Surplus"}


def parse_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()


def parse_decimal(value, default="0"):
    if value is None or value == "":
        return Decimal(default)
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return Decimal(default)


def parse_gst_rate(gst_slab, amount_incl_tax=None, tax_amount=None):
    """'GST@18%' -> 18. Falls back to deriving from amounts if the slab text
    is missing/unparseable, since a few rows only have raw amounts."""
    if gst_slab:
        match = re.search(r"(\d+(?:\.\d+)?)", str(gst_slab))
        if match:
            return Decimal(match.group(1))
    if amount_incl_tax and tax_amount:
        excl = Decimal(str(amount_incl_tax)) - Decimal(str(tax_amount))
        if excl > 0:
            return (Decimal(str(tax_amount)) / excl * 100).quantize(Decimal("0.01"))
    return Decimal("0")


def read_sheet_rows(path, sheet_name):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    header = rows[0]
    return header, rows[1:]


class Command(BaseCommand):
    help = "Import Hawks Fintech Master.xlsx + Voucher.xlsx exports. Dry-run by default; pass --apply to commit."

    def add_arguments(self, parser):
        parser.add_argument("master_file", help="Path to Master.xlsx")
        parser.add_argument("voucher_file", help="Path to Voucher.xlsx")
        parser.add_argument("--apply", action="store_true", help="Actually commit (default is dry-run)")
        parser.add_argument(
            "--username",
            default=None,
            help="Existing username to attribute created_by to (optional)",
        )

    def handle(self, *args, **options):
        self.dry_run = not options["apply"]
        self.stats = {
            "ledgers_created": 0,
            "parties_created": 0,
            "bank_accounts_created": 0,
            "products_created": 0,
            "party_opening_balances": 0,
            "ledger_opening_balances": 0,
            "bank_opening_balances": 0,
            "product_opening_stock": 0,
            "purchases": 0,
            "sales": 0,
            "sales_returns": 0,
            "payments_in": 0,
            "payments_out": 0,
            "journals": 0,
            "skipped_sale_order": 0,
            "skipped_challan_in": 0,
            "skipped_challan_out": 0,
            "skipped_missing_party_or_lines": 0,
            "zero_value_sales_or_purchases": 0,
            "zero_value_stock_only_fallback": 0,
            "inferred_opening_stock_topups": 0,
        }
        self.inferred_topup_value = Decimal("0")
        self.errors = []
        created_by = None
        if options["username"]:
            created_by = get_user_model().objects.filter(username=options["username"]).first()

        try:
            with transaction.atomic():
                self._run_import(options["master_file"], options["voucher_file"], created_by)
                self._print_summary()
                if self.dry_run:
                    self.stdout.write(self.style.WARNING("\nDRY RUN — rolling back, nothing was saved."))
                    raise _DryRunRollback()
        except _DryRunRollback:
            pass

        HawksImportRun.objects.create(
            kind=HawksImportRun.Kind.TRANSACTIONS,
            source_file=f"{options['master_file']} + {options['voucher_file']}",
            dry_run=self.dry_run,
            row_count=sum(self.stats.values()),
            imported_count=sum(v for k, v in self.stats.items() if not k.startswith("skipped")),
            detail={"stats": self.stats, "errors": self.errors},
            created_by=created_by,
        )

        if not self.dry_run:
            self.stdout.write(self.style.SUCCESS("\nAPPLIED — changes committed."))

    # ------------------------------------------------------------------
    def _run_import(self, master_file, voucher_file, created_by):
        self.accounts_by_master_group = {}  # cache: master group name -> parent Account for that type
        self.ledger_accounts = {}  # ledger Name -> Account
        self.parties_by_name = {}  # party Name -> Party
        self.bank_accounts_by_name = {}  # payment-type display name -> BankAccount
        self.items_by_name = {}  # product Name -> InventoryItem

        self.opening_balance_equity = self._get_or_create_opening_balance_equity()

        self._import_master_groups(master_file)
        self._import_ledgers(master_file, created_by)
        self._import_parties(master_file, created_by)
        self._import_payment_types(master_file, created_by)
        self._import_products(master_file, created_by)
        self._import_vouchers(voucher_file, created_by)

    def _get_or_create_opening_balance_equity(self):
        equity_parent = Account.objects.get(code=AccountCodes.OWNER_EQUITY).parent
        account, _ = Account.objects.get_or_create(
            code=OPENING_BALANCE_EQUITY_CODE,
            defaults={
                "name": "Opening Balance Equity (Hawks Fintech migration)",
                "type": Account.AccountType.EQUITY,
                "parent": equity_parent,
            },
        )
        return account

    # ------------------------------------------------------------------
    def _import_master_groups(self, master_file):
        header, rows = read_sheet_rows(master_file, "Master Groups")
        self.master_group_type = {}
        for name, type_, parent_name, is_default, sequence in rows:
            if name in EQUITY_GROUPS:
                self.master_group_type[name] = Account.AccountType.EQUITY
            else:
                self.master_group_type[name] = MASTER_GROUP_TYPE_MAP.get(type_, Account.AccountType.ASSET)

    def _import_ledgers(self, master_file, created_by):
        header, rows = read_sheet_rows(master_file, "Ledgers")
        for name, alias, hsn, master_group, as_of_date, opening_balance, tax in rows:
            account_type = self.master_group_type.get(master_group, Account.AccountType.EXPENSE)
            parent_code = {
                Account.AccountType.ASSET: AccountCodes.ASSETS,
                Account.AccountType.LIABILITY: AccountCodes.LIABILITIES,
                Account.AccountType.EQUITY: AccountCodes.EQUITY,
                Account.AccountType.INCOME: AccountCodes.INCOME,
                Account.AccountType.EXPENSE: AccountCodes.EXPENSES,
            }[account_type]
            parent = Account.objects.get(code=parent_code)
            account, created = Account.objects.get_or_create(
                code=f"HF-LEDGER-{name}"[:20],
                defaults={"name": name, "type": account_type, "parent": parent},
            )
            self.ledger_accounts[name] = account
            if created:
                self.stats["ledgers_created"] += 1

            balance = parse_decimal(opening_balance)
            if balance != 0:
                is_debit_normal = account_type in (Account.AccountType.ASSET, Account.AccountType.EXPENSE)
                lines = (
                    [
                        {"account": account, "debit": abs(balance), "credit": 0},
                        {"account": self.opening_balance_equity, "debit": 0, "credit": abs(balance)},
                    ]
                    if (balance > 0) == is_debit_normal
                    else [
                        {"account": self.opening_balance_equity, "debit": abs(balance), "credit": 0},
                        {"account": account, "debit": 0, "credit": abs(balance)},
                    ]
                )
                _post_journal_entry(
                    date=parse_date(as_of_date) or datetime.today().date(),
                    narration=f"Opening balance — {name} (Hawks Fintech migration)",
                    lines=lines,
                    source_type="manual",
                    created_by=created_by,
                )
                self.stats["ledger_opening_balances"] += 1

    def _import_parties(self, master_file, created_by):
        header, rows = read_sheet_rows(master_file, "Parties")
        for row in rows:
            (
                name, alias, party_code, party_group, phone, email, turnover, gst_type, gstin,
                gst_state, address, pincode, state, country, as_of_date, opening_balance,
                bank_name, account_no, ifsc, account_name, branch_name, pan, address2,
            ) = row
            if not name:
                continue
            party_type = Party.PartyType.CUSTOMER if party_group == "Sundry Debtors" else Party.PartyType.VENDOR
            party, created = Party.objects.get_or_create(
                name=name,
                defaults={
                    "party_type": party_type,
                    "gstin": gstin or "",
                    "email": email or "",
                    "phone": str(phone) if phone else "",
                    "address": address or "",
                },
            )
            self.parties_by_name[name] = party
            if created:
                self.stats["parties_created"] += 1

            balance = parse_decimal(opening_balance)
            if balance != 0:
                # Sundry Debtor: positive = customer owes us (Dr AR). Sundry
                # Creditor: positive = we owe vendor (Cr AP). Negative flips.
                is_debtor = party_type == Party.PartyType.CUSTOMER
                target_account = party.ar_account if is_debtor else party.ap_account
                positive_is_debit = is_debtor
                lines = (
                    [
                        {"account": target_account, "debit": abs(balance), "credit": 0, "party": party},
                        {"account": self.opening_balance_equity, "debit": 0, "credit": abs(balance)},
                    ]
                    if (balance > 0) == positive_is_debit
                    else [
                        {"account": self.opening_balance_equity, "debit": abs(balance), "credit": 0},
                        {"account": target_account, "debit": 0, "credit": abs(balance), "party": party},
                    ]
                )
                _post_journal_entry(
                    date=parse_date(as_of_date) or datetime.today().date(),
                    narration=f"Opening balance — {name} (Hawks Fintech migration)",
                    lines=lines,
                    source_type="manual",
                    created_by=created_by,
                )
                self.stats["party_opening_balances"] += 1

    def _import_payment_types(self, master_file, created_by):
        header, rows = read_sheet_rows(master_file, "Payment Types")
        for bank_name, account_name, display_name, account_number, as_of_date, branch, ifsc, opening_balance, is_default in rows:
            key = display_name or account_name or bank_name
            bank_account, created = BankAccount.objects.get_or_create(
                name=key,
                defaults={
                    "bank_name": bank_name or "",
                    "account_number": str(account_number) if account_number else "",
                    "ifsc": ifsc or "",
                },
            )
            self.bank_accounts_by_name[key] = bank_account
            if created:
                self.stats["bank_accounts_created"] += 1

            balance = parse_decimal(opening_balance)
            if balance != 0:
                lines = (
                    [
                        {"account": bank_account.ledger_account, "debit": abs(balance), "credit": 0},
                        {"account": self.opening_balance_equity, "debit": 0, "credit": abs(balance)},
                    ]
                    if balance > 0
                    else [
                        {"account": self.opening_balance_equity, "debit": abs(balance), "credit": 0},
                        {"account": bank_account.ledger_account, "debit": 0, "credit": abs(balance)},
                    ]
                )
                _post_journal_entry(
                    date=parse_date(as_of_date) or datetime.today().date(),
                    narration=f"Opening balance — {key} (Hawks Fintech migration)",
                    lines=lines,
                    source_type="manual",
                    created_by=created_by,
                )
                self.stats["bank_opening_balances"] += 1

        # Cash isn't in Payment Types (Hawks tracks it via "Payment Mode: CASH"
        # instead) — wrap the bootstrap Cash ledger account (1110) in a
        # BankAccount so post_payment() can target it like any other account.
        cash_ledger = Account.objects.get(code=AccountCodes.CASH)
        cash_account = BankAccount(name="Cash")
        cash_account.ledger_account = cash_ledger  # pre-attach so the signal skips creating a new one
        cash_account.save()
        self.bank_accounts_by_name["CASH"] = cash_account

    def _import_products(self, master_file, created_by):
        header, rows = read_sheet_rows(master_file, "Products")
        for row in rows:
            (
                name, batch_name, warehouse_name, type_, is_mfg, is_by_product, image, alias, hsn,
                product_code, product_group, unit, barcode, tax_rate, discount, discount_pct,
                price_per_unit, mfg_date, exp_date, purchase_price, purchase_has_tax, selling_price,
                selling_has_tax, quantity, available_quantity, reserved_quantity, labour, electricity,
                logistics, packaging, other, as_of_date, description,
            ) = row
            if not name:
                continue
            sku = (product_code or name).strip()[:64]

            item, created = InventoryItem.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "description": description or "",
                    "unit": unit or "pcs",
                },
            )
            self.items_by_name[name] = item
            if created:
                self.stats["products_created"] += 1

            qty = parse_decimal(available_quantity if available_quantity is not None else quantity)
            if qty != 0:
                cost = parse_decimal(purchase_price) or parse_decimal(selling_price)
                try:
                    record_stock_movement(
                        item=item,
                        qty=qty,
                        unit_cost=cost,
                        movement_type="opening",
                        note="Hawks Fintech migration opening stock",
                        created_by=created_by,
                    )
                    self.stats["product_opening_stock"] += 1
                except InsufficientStockError as exc:
                    self.errors.append(f"Product opening stock '{name}': {exc}")

    # ------------------------------------------------------------------
    def _import_vouchers(self, voucher_file, created_by):
        header, rows = read_sheet_rows(voucher_file, "Transaction")
        col = {name: i for i, name in enumerate(header)}

        i = 0
        while i < len(rows):
            row = rows[i]
            vtype = row[col["Type"]]

            if vtype == "Product":
                i += 1
                continue

            lines = []
            j = i + 1
            while j < len(rows) and rows[j][col["Type"]] == "Product":
                lines.append(rows[j])
                j += 1

            journal_particulars = []
            if vtype == "Journal":
                voucher_id = str(row[col["Id"]]).split(".")[0] if row[col["Id"]] else None
                k = i + 1
                while k < len(rows) and rows[k][col["Type"]] == "Journal" and rows[k][col["transaction Id"]]:
                    if str(rows[k][col["transaction Id"]]).split(".")[0] == voucher_id:
                        journal_particulars.append(rows[k])
                        k += 1
                    else:
                        break
                j = max(j, k)

            try:
                if vtype == "Opening Balance":
                    pass  # superseded by Parties sheet's own Opening Balance column — skip to avoid double-counting
                elif vtype == "Purchase":
                    self._import_purchase(row, lines, col, created_by)
                elif vtype == "Sale":
                    self._import_sale(row, lines, col, created_by)
                elif vtype == "Sale Return":
                    self._import_sale_return(row, lines, col, created_by)
                elif vtype == "Payment-In":
                    self._import_payment(row, col, "in", created_by)
                elif vtype == "Payment-Out":
                    self._import_payment(row, col, "out", created_by)
                elif vtype == "Journal":
                    self._import_journal(row, journal_particulars, col, created_by)
                elif vtype == "Sale Order":
                    self.stats["skipped_sale_order"] += 1
                elif vtype == "Challan In":
                    self.stats["skipped_challan_in"] += 1
                elif vtype == "Challan Out":
                    self.stats["skipped_challan_out"] += 1
            except Exception as exc:  # noqa: BLE001 — collect and continue; summary shows every failure
                self.errors.append(f"Row {i} ({vtype}, id={row[col['Id']]}): {exc}")

            i = j

    def _ensure_sufficient_stock(self, item, required_qty, fallback_unit_cost, created_by):
        """Hawks Fintech's Purchase vouchers are far sparser than its Sales
        (many acquisitions were evidently informal/never entered as a formal
        Purchase) — most items would otherwise fail with insufficient stock.
        Tops up exactly the shortfall as a clearly-labeled, audited opening
        stock adjustment so the sale can proceed; total inferred value is
        reported prominently so the user can sanity-check it against reality."""
        item.refresh_from_db()
        shortfall = required_qty - item.qty_on_hand
        if shortfall > 0:
            unit_cost = fallback_unit_cost if fallback_unit_cost > 0 else (item.avg_cost or Decimal("0"))
            record_stock_movement(
                item=item,
                qty=shortfall,
                unit_cost=unit_cost,
                movement_type="opening",
                note="Inferred opening stock — insufficient recorded purchase history in Hawks Fintech export",
                created_by=created_by,
            )
            self.stats["inferred_opening_stock_topups"] += 1
            self.inferred_topup_value += shortfall * unit_cost

    def _resolve_item(self, product_name):
        item = self.items_by_name.get(product_name)
        if item is None:
            item, _ = InventoryItem.objects.get_or_create(
                sku=product_name[:64], defaults={"name": product_name, "unit": "pcs"}
            )
            self.items_by_name[product_name] = item
        return item

    def _line_items(self, lines, col):
        result = []
        for line in lines:
            qty = parse_decimal(line[col["Quantity"]], default="1") or Decimal("1")
            amount_incl_tax = parse_decimal(line[col["Amount"]])
            tax_amount = parse_decimal(line[col["Tax Amount"]])
            price_per_unit = parse_decimal(line[col["Price Per Unit"]])
            unit_price_excl = (
                price_per_unit if price_per_unit > 0 else ((amount_incl_tax - tax_amount) / qty if qty else Decimal("0"))
            )
            tax_rate = parse_gst_rate(line[col["Gst Slab"]], amount_incl_tax, tax_amount)
            result.append(
                {
                    "item": self._resolve_item(line[col["Product Name"]]),
                    "qty": qty,
                    "unit_price": unit_price_excl,
                    "tax_rate": tax_rate,
                }
            )
        return result

    def _import_purchase(self, row, lines, col, created_by):
        party = self.parties_by_name.get(row[col["Party Name"]])
        if party is None or not lines:
            self.stats["skipped_missing_party_or_lines"] += 1
            return
        items = self._line_items(lines, col)
        date = parse_date(row[col["Order Date"]]) or datetime.today().date()

        if all(l["unit_price"] == 0 for l in items):
            # Zero-cost purchase has no GL impact (Dr Inventory 0 / Cr AP 0 is
            # not a real entry) but the stock quantity still arrived — record
            # the movement directly rather than posting a valueless bill.
            for l in items:
                record_stock_movement(
                    item=l["item"], qty=l["qty"], unit_cost=Decimal("0"), movement_type="purchase",
                    note=f"Hawks Fintech zero-value purchase — {party.name}", created_by=created_by,
                )
            self.stats["zero_value_stock_only_fallback"] += 1
            return

        post_purchase_bill(
            vendor=party,
            date=date,
            bill_number=str(row[col["Suppliers Invoice Number"]] or ""),
            lines=[{"item": l["item"], "qty": l["qty"], "unit_cost": l["unit_price"], "tax_rate": l["tax_rate"]} for l in items],
            created_by=created_by,
        )
        self.stats["purchases"] += 1

    def _import_sale(self, row, lines, col, created_by):
        party = self.parties_by_name.get(row[col["Party Name"]])
        if party is None or not lines:
            self.stats["skipped_missing_party_or_lines"] += 1
            return
        items = self._line_items(lines, col)
        if all(l["unit_price"] == 0 for l in items):
            self.stats["zero_value_sales_or_purchases"] += 1

        # Top up per ITEM (summed across every line in this voucher, not
        # line-by-line) — two lines selling the same item in one voucher must
        # be checked against their combined draw, not each in isolation.
        required_by_item = {}
        cost_by_item = {}
        for l in items:
            required_by_item[l["item"].pk] = required_by_item.get(l["item"].pk, Decimal("0")) + l["qty"]
            cost_by_item[l["item"].pk] = (l["item"], l["unit_price"])
        for item_pk, required_qty in required_by_item.items():
            item, fallback_cost = cost_by_item[item_pk]
            self._ensure_sufficient_stock(item, required_qty, fallback_cost, created_by)

        invoice_lines = [
            {"item": l["item"], "qty": l["qty"], "unit_price": l["unit_price"], "tax_rate": l["tax_rate"]}
            for l in items
        ]
        date = parse_date(row[col["Order Date"]]) or datetime.today().date()
        try:
            post_sales_invoice(customer=party, date=date, lines=invoice_lines, created_by=created_by)
            self.stats["sales"] += 1
        except UnbalancedEntryError:
            # Truly zero-value AND zero-cost-basis (a free/no-cost giveaway
            # already at 0 avg_cost) — nothing to post financially, but the
            # units still left, so move stock only.
            for l in items:
                record_stock_movement(
                    item=l["item"], qty=-l["qty"], unit_cost=l["item"].avg_cost, movement_type="sale",
                    note=f"Hawks Fintech zero-value sale — {party.name}", created_by=created_by,
                )
            self.stats["zero_value_stock_only_fallback"] += 1

    def _import_sale_return(self, row, lines, col, created_by):
        """Mirror image of a sale: stock comes back in, revenue/AR/GST reverse."""
        party = self.parties_by_name.get(row[col["Party Name"]])
        if party is None or not lines:
            return
        items = self._line_items(lines, col)
        date = parse_date(row[col["Order Date"]]) or datetime.today().date()

        subtotal = tax_total = Decimal("0")
        for l in items:
            record_stock_movement(
                item=l["item"], qty=l["qty"], unit_cost=l["unit_price"], movement_type="adjustment",
                note="Hawks Fintech sale return", created_by=created_by,
            )
            line_amount = l["qty"] * l["unit_price"]
            subtotal += line_amount
            tax_total += line_amount * l["tax_rate"] / 100
        total = subtotal + tax_total

        je_lines = [
            {"account": Account.objects.get(code=AccountCodes.SALES_INCOME), "debit": subtotal, "credit": 0},
            {"account": party.ar_account, "debit": 0, "credit": total, "party": party},
        ]
        if tax_total > 0:
            je_lines.append(
                {"account": Account.objects.get(code=AccountCodes.GST_OUTPUT_TAX), "debit": tax_total, "credit": 0}
            )
        _post_journal_entry(
            date=date, narration=f"Sale return — {party.name} (Hawks Fintech migration)",
            lines=je_lines, source_type="manual", created_by=created_by,
        )
        self.stats["sales_returns"] += 1

    def _import_payment(self, row, col, direction, created_by):
        party = self.parties_by_name.get(row[col["Party Name"]])
        ledger_name = row[col["Ledger Name"]]
        amount = parse_decimal(row[col["Amount"]])
        date = parse_date(row[col["Order Date"]]) or datetime.today().date()
        payment_type = row[col["Payment Type Id"]]
        payment_mode = row[col["Payment Mode"]]
        bank_key = payment_type or ("CASH" if payment_mode == "CASH" else None)
        bank_account = self.bank_accounts_by_name.get(bank_key) or self.bank_accounts_by_name.get("CASH")

        if amount == 0:
            self.stats["skipped_missing_party_or_lines"] += 1
            self.errors.append(f"Skipped Payment-{direction} id={row[col['Id']]}: zero amount")
            return

        if party is not None:
            post_payment(
                direction=direction, party=party, bank_account=bank_account, amount=amount, date=date,
                reference=row[col["Notes"]] or "", created_by=created_by,
            )
            self.stats[f"payments_{direction}"] += 1
            return

        # No party — this is a payment against a GL ledger (e.g. an expense
        # like "CARRYING" or "MISCELANEOUS"), not a customer/vendor. Post a
        # direct two-line entry against that ledger instead of post_payment()
        # (which requires a party).
        ledger_account = self.ledger_accounts.get(ledger_name)
        if ledger_account is None:
            self.stats["skipped_missing_party_or_lines"] += 1
            self.errors.append(
                f"Skipped Payment-{direction} id={row[col['Id']]}: no party and unknown ledger {ledger_name!r}"
            )
            return

        if direction == "in":
            lines = [
                {"account": bank_account.ledger_account, "debit": amount, "credit": 0},
                {"account": ledger_account, "debit": 0, "credit": amount},
            ]
        else:
            lines = [
                {"account": ledger_account, "debit": amount, "credit": 0},
                {"account": bank_account.ledger_account, "debit": 0, "credit": amount},
            ]
        _post_journal_entry(
            date=date,
            narration=f"Payment-{direction} — {ledger_name} (Hawks Fintech migration)",
            lines=lines,
            source_type="manual",
            created_by=created_by,
        )
        self.stats[f"payments_{direction}"] += 1

    def _import_journal(self, row, particulars, col, created_by):
        if not particulars:
            return
        date = parse_date(row[col["Order Date"]]) or datetime.today().date()
        je_lines = []
        for p in particulars:
            amount = parse_decimal(p[col["Amount"]])
            entry_type = p[col["Journal Entry Type"]]
            ptype = p[col["Particular Type"]]
            pname = p[col["Particular Name"]]

            if ptype == "PARTY":
                party = self.parties_by_name.get(pname)
                if party is None:
                    raise ValueError(f"Unknown party in journal: {pname}")
                account = party.ar_account if party.party_type == Party.PartyType.CUSTOMER else party.ap_account
                je_lines.append(
                    {"account": account, "party": party,
                     "debit": amount if entry_type == "DEBIT" else 0,
                     "credit": amount if entry_type == "CREDIT" else 0}
                )
            elif ptype == "LEDGER":
                account = self.ledger_accounts.get(pname)
                if account is None:
                    raise ValueError(f"Unknown ledger in journal: {pname}")
                je_lines.append(
                    {"account": account,
                     "debit": amount if entry_type == "DEBIT" else 0,
                     "credit": amount if entry_type == "CREDIT" else 0}
                )
            elif ptype in ("PAYMENT_TYPE", "CASH"):
                bank = self.bank_accounts_by_name.get(pname) or self.bank_accounts_by_name.get("CASH")
                je_lines.append(
                    {"account": bank.ledger_account,
                     "debit": amount if entry_type == "DEBIT" else 0,
                     "credit": amount if entry_type == "CREDIT" else 0}
                )

        if len(je_lines) >= 2:
            _post_journal_entry(
                date=date, narration="Journal entry (Hawks Fintech migration)",
                lines=je_lines, source_type="manual", created_by=created_by,
            )
            self.stats["journals"] += 1

    # ------------------------------------------------------------------
    def _print_summary(self):
        self.stdout.write(self.style.SUCCESS("\n=== Import Summary ==="))
        for key, value in self.stats.items():
            self.stdout.write(f"  {key}: {value}")
        if self.stats["inferred_opening_stock_topups"]:
            self.stdout.write(
                self.style.WARNING(
                    f"\n  Inferred opening stock value: {self.inferred_topup_value:.2f} "
                    f"(across {self.stats['inferred_opening_stock_topups']} item(s) — Hawks Fintech's "
                    "recorded Purchase history doesn't cover all Sales; this fills the gap so sales "
                    "can post, but it's an ASSUMPTION, not a recorded fact — verify against a physical count.)"
                )
            )
        if self.errors:
            self.stdout.write(self.style.WARNING(f"\n{len(self.errors)} error(s):"))
            for err in self.errors[:50]:
                self.stdout.write(f"  - {err}")

        bs = balance_sheet()
        self.stdout.write("\n=== Resulting Balance Sheet ===")
        self.stdout.write(f"  Assets total: {bs['assets_total']}")
        self.stdout.write(f"  Liabilities total: {bs['liabilities_total']}")
        self.stdout.write(f"  Equity total: {bs['equity_total']}")
        self.stdout.write(f"  Retained earnings: {bs['retained_earnings']}")
        self.stdout.write(f"  Total L+E: {bs['total_liabilities_and_equity']}")
        self.stdout.write(self.style.SUCCESS("  BALANCED") if bs["balanced"] else self.style.ERROR("  NOT BALANCED"))


class _DryRunRollback(Exception):
    pass
