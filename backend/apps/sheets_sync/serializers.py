from rest_framework import serializers

from .models import ImportBatch


class ImportBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImportBatch
        fields = ["id", "status", "row_count", "changed_count", "detail", "error", "created_by", "created_at"]
        read_only_fields = fields
