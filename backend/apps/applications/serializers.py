
from django.utils import timezone
from rest_framework import serializers

from .models import (
    ApplicationStatusHistory,
    JobApplication,
    SavedJob,
)


class SavedJobSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(
        source="job.title",
        read_only=True,
    )
    company_name = serializers.CharField(
        source="job.company.name",
        read_only=True,
    )

    class Meta:
        model = SavedJob
        fields = [
            "id",
            "job",
            "job_title",
            "company_name",
            "saved_at",
        ]
        read_only_fields = ["id", "saved_at"]


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    new_status_display = serializers.CharField(
        source="get_new_status_display",
        read_only=True,
    )

    class Meta:
        model = ApplicationStatusHistory
        fields = [
            "id",
            "previous_status",
            "new_status",
            "new_status_display",
            "remarks",
            "changed_at",
        ]
        read_only_fields = fields


class JobApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(
        source="job.title",
        read_only=True,
    )
    company_name = serializers.CharField(
        source="job.company.name",
        read_only=True,
    )
    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )
    status_history = ApplicationStatusHistorySerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "job",
            "job_title",
            "company_name",
            "status",
            "status_display",
            "applied_at",
            "application_url",
            "notes",
            "contact_person",
            "contact_email",
            "expected_salary",
            "follow_up_date",
            "status_history",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "applied_at",
            "status_history",
            "created_at",
            "updated_at",
        ]

    def validate_job(self, job):
        user = self.context["request"].user

        if JobApplication.objects.filter(
            user=user,
            job=job,
        ).exists():
            raise serializers.ValidationError(
                "You have already tracked an application for this job."
            )

        return job

    def create(self, validated_data):
        return JobApplication.objects.create(
            **validated_data,
            applied_at=timezone.now(),
        )
