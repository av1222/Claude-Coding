from rest_framework import serializers

from apps.banking.models import BankAccount
from apps.parties.models import Party
from apps.purchases.models import PurchaseBill
from apps.sales.models import SalesInvoice

from .models import Payment, PaymentAllocation

ALLOCATABLE_MODELS = {"salesinvoice": SalesInvoice, "purchasebill": PurchaseBill}


class PaymentAllocationSerializer(serializers.ModelSerializer):
    target_type = serializers.SerializerMethodField()
    target_id = serializers.IntegerField(source="object_id", read_only=True)

    class Meta:
        model = PaymentAllocation
        fields = ["id", "target_type", "target_id", "allocated_amount"]

    def get_target_type(self, obj):
        return obj.content_type.model


class PaymentSerializer(serializers.ModelSerializer):
    party_name = serializers.CharField(source="party.name", read_only=True)
    bank_account_name = serializers.CharField(source="bank_account.name", read_only=True)
    allocations = PaymentAllocationSerializer(many=True, read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "direction",
            "party",
            "party_name",
            "bank_account",
            "bank_account_name",
            "amount",
            "date",
            "method",
            "reference",
            "journal_entry",
            "created_by",
            "created_at",
            "allocations",
        ]
        read_only_fields = fields


class PaymentAllocationInputSerializer(serializers.Serializer):
    target_type = serializers.ChoiceField(choices=list(ALLOCATABLE_MODELS.keys()))
    target_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)

    def validate(self, data):
        model = ALLOCATABLE_MODELS[data["target_type"]]
        try:
            data["target"] = model.objects.get(pk=data["target_id"])
        except model.DoesNotExist:
            raise serializers.ValidationError(f"{data['target_type']} {data['target_id']} not found")
        return data


class PaymentCreateSerializer(serializers.Serializer):
    direction = serializers.ChoiceField(choices=Payment.Direction.choices)
    party = serializers.PrimaryKeyRelatedField(queryset=Party.objects.all())
    bank_account = serializers.PrimaryKeyRelatedField(queryset=BankAccount.objects.all())
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    date = serializers.DateField()
    method = serializers.ChoiceField(choices=Payment.Method.choices, default=Payment.Method.BANK_TRANSFER)
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    allocations = PaymentAllocationInputSerializer(many=True, required=False, default=list)
