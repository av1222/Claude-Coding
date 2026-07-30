from rest_framework import serializers

from apps.inventory.models import InventoryItem
from apps.parties.models import Party

from .models import SalesInvoice, SalesInvoiceLine


class SalesInvoiceLineSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True)

    class Meta:
        model = SalesInvoiceLine
        fields = ["id", "item", "item_name", "qty", "unit_price", "tax_rate", "unit_cost"]


class SalesInvoiceSerializer(serializers.ModelSerializer):
    lines = SalesInvoiceLineSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)

    class Meta:
        model = SalesInvoice
        fields = [
            "id",
            "customer",
            "customer_name",
            "invoice_number",
            "date",
            "due_date",
            "subtotal",
            "tax_amount",
            "total_amount",
            "cogs_amount",
            "journal_entry",
            "created_by",
            "created_at",
            "lines",
        ]
        read_only_fields = fields


class SalesInvoiceLineInputSerializer(serializers.Serializer):
    item = serializers.PrimaryKeyRelatedField(queryset=InventoryItem.objects.all())
    qty = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_price = serializers.DecimalField(max_digits=14, decimal_places=2)
    tax_rate = serializers.DecimalField(max_digits=5, decimal_places=2, default=0)


class SalesInvoiceCreateSerializer(serializers.Serializer):
    customer = serializers.PrimaryKeyRelatedField(queryset=Party.objects.all())
    invoice_number = serializers.CharField(required=False, allow_blank=True, default="")
    date = serializers.DateField()
    due_date = serializers.DateField(required=False, allow_null=True, default=None)
    lines = SalesInvoiceLineInputSerializer(many=True)

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError("A sales invoice needs at least one line.")
        return value
