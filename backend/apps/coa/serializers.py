from rest_framework import serializers

from apps.parties.models import Party

from .models import Account, JournalEntry, JournalLine


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["id", "code", "name", "type", "parent", "is_group", "is_active"]


class JournalLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = JournalLine
        fields = ["id", "account", "party", "debit", "credit", "description"]


class JournalLineInputSerializer(serializers.Serializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())
    party = serializers.PrimaryKeyRelatedField(
        queryset=Party.objects.all(), required=False, allow_null=True
    )
    debit = serializers.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit = serializers.DecimalField(max_digits=14, decimal_places=2, default=0)
    description = serializers.CharField(required=False, allow_blank=True, default="")


class JournalEntrySerializer(serializers.ModelSerializer):
    lines = JournalLineSerializer(many=True, read_only=True)

    class Meta:
        model = JournalEntry
        fields = [
            "id",
            "date",
            "narration",
            "source_type",
            "posted_at",
            "created_by",
            "created_at",
            "lines",
        ]
        read_only_fields = fields


class JournalEntryCreateSerializer(serializers.Serializer):
    date = serializers.DateField()
    narration = serializers.CharField(required=False, allow_blank=True, default="")
    lines = JournalLineInputSerializer(many=True)

    def validate_lines(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("A journal entry needs at least two lines.")
        return value
