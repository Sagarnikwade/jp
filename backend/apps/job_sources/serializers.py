
from rest_framework import serializers

from .models import JobSource


class JobSourceSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )
    source_type_display = serializers.CharField(
        source="get_source_type_display",
        read_only=True,
    )

    class Meta:
        model = JobSource
        fields = [
            "id",
            "company",
            "company_name",
            "source_type",
            "source_type_display",
            "source_name",
            "source_url",
            "tenant_id",
            "board_token",
            "api_endpoint",
            "is_active",
            "last_synced_at",
            "next_sync_at",
            "consecutive_failures",
            "last_error",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "last_synced_at",
            "consecutive_failures",
            "last_error",
            "created_at",
            "updated_at",
        ]
