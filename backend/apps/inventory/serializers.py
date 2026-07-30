from rest_framework import serializers

from .models import InventoryItem, StockMovement


class InventoryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryItem
        fields = [
            "id",
            "name",
            "description",
            "generation",
            "cpu",
            "config",
            "unit",
            "reorder_level",
            "selling_price",
            "qty_on_hand",
            "avg_cost",
            "is_active",
        ]
        read_only_fields = ["qty_on_hand", "avg_cost"]


class StockMovementSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "item",
            "item_name",
            "qty",
            "unit_cost",
            "movement_type",
            "note",
            "created_by",
            "created_at",
        ]
        read_only_fields = ["unit_cost", "created_by", "created_at"]


class StockMovementCreateSerializer(serializers.Serializer):
    """For opening stock / manual adjustments — the only movement types postable
    directly via this endpoint. Purchase/sale movements are created by their own
    document-posting services (Phase 3/4), not through this generic entry point."""

    item = serializers.PrimaryKeyRelatedField(queryset=InventoryItem.objects.all())
    qty = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    movement_type = serializers.ChoiceField(
        choices=[
            StockMovement.MovementType.OPENING,
            StockMovement.MovementType.ADJUSTMENT,
        ]
    )
    note = serializers.CharField(required=False, allow_blank=True, default="")
