from rest_framework import serializers

from apps.inventory.models import InventoryItem
from apps.parties.models import Party

from .models import PurchaseBill, PurchaseBillLine


class PurchaseBillLineSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True)

    class Meta:
        model = PurchaseBillLine
        fields = ["id", "item", "item_name", "qty", "unit_cost", "tax_rate"]


class PurchaseBillSerializer(serializers.ModelSerializer):
    lines = PurchaseBillLineSerializer(many=True, read_only=True)
    vendor_name = serializers.CharField(source="vendor.name", read_only=True)

    class Meta:
        model = PurchaseBill
        fields = [
            "id",
            "vendor",
            "vendor_name",
            "bill_number",
            "date",
            "due_date",
            "subtotal",
            "tax_amount",
            "total_amount",
            "journal_entry",
            "created_by",
            "created_at",
            "lines",
        ]
        read_only_fields = fields


class PurchaseBillLineInputSerializer(serializers.Serializer):
    item = serializers.PrimaryKeyRelatedField(queryset=InventoryItem.objects.all())
    qty = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=2)
    tax_rate = serializers.DecimalField(max_digits=5, decimal_places=2, default=0)


class PurchaseBillCreateSerializer(serializers.Serializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Party.objects.all())
    bill_number = serializers.CharField(required=False, allow_blank=True, default="")
    date = serializers.DateField()
    due_date = serializers.DateField(required=False, allow_null=True, default=None)
    lines = PurchaseBillLineInputSerializer(many=True)

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError("A purchase bill needs at least one line.")
        return value
