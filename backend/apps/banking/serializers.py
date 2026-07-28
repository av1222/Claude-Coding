from rest_framework import serializers

from .models import BankAccount


class BankAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankAccount
        fields = [
            "id",
            "name",
            "account_number",
            "bank_name",
            "ifsc",
            "ledger_account",
            "is_active",
        ]
        read_only_fields = ["ledger_account"]
