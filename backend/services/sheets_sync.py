"""
Google Sheets stock sync, per the approved design: the app stays the sole
system of record. Export is a one-directional, conflict-free mirror; import
is explicit and audited — never a live two-way sync (Sheets has no locking or
transactional guarantees, so treating it as authoritative risks silently
corrupting inventory data).

Requires a Google Cloud service account before it can do anything real:
  1. Create a service account in Google Cloud Console, enable the Sheets API.
  2. Download its JSON key, set GOOGLE_SHEETS_CREDENTIALS_JSON to that file's path.
  3. Share the target Google Sheet with the service account's email (Editor access).
  4. Set GOOGLE_SHEETS_SPREADSHEET_ID to the sheet's ID (from its URL).
Until all of that is configured, every function here raises SheetsNotConfiguredError
with instructions rather than a confusing library traceback.
"""

from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction

from apps.inventory.models import InventoryItem
from apps.sheets_sync.models import ImportBatch
from services.inventory import InsufficientStockError, record_stock_movement

STOCK_SNAPSHOT_TAB = "Stock Snapshot"
BULK_UPDATE_TAB = "Bulk Update"


class SheetsNotConfiguredError(Exception):
    pass


def _get_spreadsheet():
    if not settings.GOOGLE_SHEETS_CREDENTIALS_JSON or not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
        raise SheetsNotConfiguredError(
            "Google Sheets isn't configured yet. Set GOOGLE_SHEETS_CREDENTIALS_JSON "
            "(path to a service account key file) and GOOGLE_SHEETS_SPREADSHEET_ID "
            "(the target sheet's ID) in the environment, and share that sheet with "
            "the service account's email as an Editor."
        )
    import gspread

    gc = gspread.service_account(filename=settings.GOOGLE_SHEETS_CREDENTIALS_JSON)
    return gc.open_by_key(settings.GOOGLE_SHEETS_SPREADSHEET_ID)


def export_stock_snapshot():
    """Overwrites the Stock Snapshot tab with current stock levels. Pure mirror
    — the Sheet is never read back from this tab, so no conflict risk."""
    spreadsheet = _get_spreadsheet()
    try:
        worksheet = spreadsheet.worksheet(STOCK_SNAPSHOT_TAB)
    except Exception:
        worksheet = spreadsheet.add_worksheet(title=STOCK_SNAPSHOT_TAB, rows=1000, cols=6)

    items = InventoryItem.objects.filter(is_active=True).order_by("sku")
    rows = [["SKU", "Name", "Unit", "Qty on hand", "Avg cost", "Value"]]
    for item in items:
        rows.append(
            [
                item.sku,
                item.name,
                item.unit,
                str(item.qty_on_hand),
                str(item.avg_cost),
                str(item.qty_on_hand * item.avg_cost),
            ]
        )
    worksheet.clear()
    worksheet.update(rows)
    return {"tab": STOCK_SNAPSHOT_TAB, "rows_written": len(rows) - 1}


def _read_bulk_update_rows():
    """Reads the Bulk Update tab: expected columns SKU, New Qty. Returns raw
    (row_number, sku, new_qty_raw) tuples — validation happens in preview()."""
    spreadsheet = _get_spreadsheet()
    worksheet = spreadsheet.worksheet(BULK_UPDATE_TAB)
    values = worksheet.get_all_values()
    rows = []
    for i, row in enumerate(values[1:], start=2):  # skip header row
        if not row or not row[0].strip():
            continue
        sku = row[0].strip()
        new_qty_raw = row[1].strip() if len(row) > 1 else ""
        rows.append((i, sku, new_qty_raw))
    return rows


def preview_bulk_import():
    """Validates the Bulk Update tab against current stock without writing
    anything — the diff shown to the user before they confirm."""
    raw_rows = _read_bulk_update_rows()
    items_by_sku = {item.sku: item for item in InventoryItem.objects.all()}

    diff = []
    for row_number, sku, new_qty_raw in raw_rows:
        item = items_by_sku.get(sku)
        if item is None:
            diff.append({"row": row_number, "sku": sku, "error": f"Unknown SKU '{sku}'"})
            continue
        try:
            new_qty = Decimal(new_qty_raw)
        except InvalidOperation:
            diff.append({"row": row_number, "sku": sku, "error": f"Invalid quantity '{new_qty_raw}'"})
            continue
        delta = new_qty - item.qty_on_hand
        if item.qty_on_hand + delta < 0:
            diff.append(
                {"row": row_number, "sku": sku, "error": f"Would take stock negative ({new_qty})"}
            )
            continue
        diff.append(
            {
                "row": row_number,
                "sku": sku,
                "item_id": item.pk,
                "current_qty": item.qty_on_hand,
                "new_qty": new_qty,
                "delta": delta,
            }
        )
    return diff


def apply_bulk_import(created_by=None):
    """Re-validates fresh (doesn't trust a client-cached preview) and, only if
    every row is clean, applies all changes as StockMovements in one atomic
    batch plus an audit ImportBatch record. Any error aborts the stock changes
    — but the FAILED audit record itself must survive, so it's created outside
    that atomic block rather than being rolled back along with it."""
    diff = preview_bulk_import()
    errors = [row for row in diff if "error" in row]
    if errors:
        ImportBatch.objects.create(
            status=ImportBatch.Status.FAILED,
            row_count=len(diff),
            changed_count=0,
            detail=diff,
            error=f"{len(errors)} row(s) failed validation; no changes applied",
            created_by=created_by,
        )
        raise ValueError(f"{len(errors)} row(s) failed validation; no changes applied: {errors}")

    try:
        return _apply_clean_diff(diff, created_by=created_by)
    except ValueError as exc:
        # Stock moved between preview and apply (race with another posting) —
        # log it same as an upfront validation failure, outside the rolled-back transaction.
        ImportBatch.objects.create(
            status=ImportBatch.Status.FAILED,
            row_count=len(diff),
            changed_count=0,
            detail=diff,
            error=str(exc),
            created_by=created_by,
        )
        raise


@transaction.atomic
def _apply_clean_diff(diff, created_by=None):
    changed = [row for row in diff if row["delta"] != 0]
    for row in changed:
        item = InventoryItem.objects.get(pk=row["item_id"])
        try:
            record_stock_movement(
                item=item,
                qty=row["delta"],
                movement_type="sheet_import",
                note=f"Sheets bulk import row {row['row']}",
                created_by=created_by,
            )
        except InsufficientStockError as exc:
            raise ValueError(str(exc))

    batch = ImportBatch.objects.create(
        status=ImportBatch.Status.APPLIED,
        row_count=len(diff),
        changed_count=len(changed),
        detail=diff,
        created_by=created_by,
    )
    return batch
