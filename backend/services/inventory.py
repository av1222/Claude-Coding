"""
Atomic stock-movement posting. Mirrors services/posting.py's role for the
ledger: this is the only place InventoryItem.qty_on_hand/avg_cost may change,
and StockMovement rows are append-only once created.
"""

from decimal import Decimal

from django.db import transaction

from apps.inventory.models import InventoryItem, StockMovement


class InsufficientStockError(Exception):
    pass


@transaction.atomic
def record_stock_movement(
    *,
    item,
    qty,
    unit_cost=None,
    movement_type,
    note="",
    created_by=None,
    source=None,
):
    """
    qty > 0 is incoming (opening/purchase/positive adjustment/sheet import) and
    recomputes avg_cost as a weighted average. qty < 0 is outgoing (sale/negative
    adjustment) and consumes at the item's current avg_cost, leaving it unchanged.
    """
    qty = Decimal(qty)
    if qty == 0:
        raise ValueError("Stock movement quantity must be non-zero")

    item = InventoryItem.objects.select_for_update().get(pk=item.pk if isinstance(item, InventoryItem) else item)

    if qty > 0:
        movement_unit_cost = Decimal(unit_cost) if unit_cost is not None else item.avg_cost
        new_qty = item.qty_on_hand + qty
        if new_qty > 0:
            item.avg_cost = (
                (item.qty_on_hand * item.avg_cost) + (qty * movement_unit_cost)
            ) / new_qty
        item.qty_on_hand = new_qty
    else:
        movement_unit_cost = item.avg_cost
        new_qty = item.qty_on_hand + qty
        if new_qty < 0:
            raise InsufficientStockError(
                f"{item.name}: cannot remove {-qty} units, only {item.qty_on_hand} on hand"
            )
        item.qty_on_hand = new_qty

    item.save(update_fields=["qty_on_hand", "avg_cost"])

    movement = StockMovement(
        item=item,
        qty=qty,
        unit_cost=movement_unit_cost,
        movement_type=movement_type,
        note=note,
        created_by=created_by,
    )
    if source is not None:
        movement.source = source
    movement.save()
    return movement
