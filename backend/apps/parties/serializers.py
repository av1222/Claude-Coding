from rest_framework import serializers

from .models import Party


class PartySerializer(serializers.ModelSerializer):
    class Meta:
        model = Party
        fields = [
            "id",
            "name",
            "party_type",
            "gstin",
            "email",
            "phone",
            "address",
            "ar_account",
            "ap_account",
            "is_active",
        ]
        read_only_fields = ["ar_account", "ap_account"]
