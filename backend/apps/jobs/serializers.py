
from rest_framework import serializers

from .models import Job


class JobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True,
    )
    source_name = serializers.CharField(
        source="source.source_name",
        read_only=True,
        default=None,
    )
    work_mode_display = serializers.CharField(
        source="get_work_mode_display",
        read_only=True,
    )
    employment_type_display = serializers.CharField(
        source="get_employment_type_display",
        read_only=True,
    )
    salary_period_display = serializers.CharField(
        source="get_salary_period_display",
        read_only=True,
    )
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Job
        fields = [
            "id",
            "company",
            "company_name",
            "source",
            "source_name",
            "external_job_id",
            "title",
            "slug",
            "description",
            "requirements",
            "responsibilities",
            "category",
            "experience_min",
            "experience_max",
            "skills",
            "location",
            "city",
            "state",
            "country",
            "work_mode",
            "work_mode_display",
            "employment_type",
            "employment_type_display",
            "salary_min",
            "salary_max",
            "salary_currency",
            "salary_period",
            "salary_period_display",
            "application_url",
            "source_url",
            "posted_at",
            "expires_at",
            "is_active",
            "is_expired",
            "first_seen_at",
            "last_seen_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "slug",
            "fingerprint",
            "first_seen_at",
            "last_seen_at",
            "created_at",
            "updated_at",
        ]
