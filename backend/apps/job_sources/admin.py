
from django.contrib import admin

from .models import JobSource, JobSyncHistory


@admin.register(JobSource)
class JobSourceAdmin(admin.ModelAdmin):
    list_display = (
        "source_name",
        "source_type",
        "company",
        "is_active",
        "last_synced_at",
        "next_sync_at",
        "consecutive_failures",
    )

    list_filter = (
        "source_type",
        "is_active",
        "company",
    )

    search_fields = (
        "source_name",
        "company__name",
        "source_url",
        "tenant_id",
        "board_token",
    )

    readonly_fields = (
        "last_synced_at",
        "consecutive_failures",
        "last_error",
        "created_at",
        "updated_at",
    )

    list_select_related = ("company",)

    ordering = ("company__name", "source_type")

    fieldsets = (
        (
            "Source Information",
            {
                "fields": (
                    "company",
                    "source_type",
                    "source_name",
                    "source_url",
                    "is_active",
                )
            },
        ),
        (
            "ATS Configuration",
            {
                "fields": (
                    "tenant_id",
                    "board_token",
                    "api_endpoint",
                )
            },
        ),
        (
            "Synchronization",
            {
                "fields": (
                    "last_synced_at",
                    "next_sync_at",
                    "consecutive_failures",
                    "last_error",
                )
            },
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )


@admin.register(JobSyncHistory)
class JobSyncHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "job_source",
        "status",
        "started_at",
        "completed_at",
        "fetched_count",
        "created_count",
        "updated_count",
        "failed_count",
    )

    list_filter = (
        "status",
        "started_at",
    )

    search_fields = (
        "job_source__source_name",
        "job_source__company__name",
        "error_message",
    )

    readonly_fields = (
        "job_source",
        "status",
        "started_at",
        "completed_at",
        "fetched_count",
        "created_count",
        "updated_count",
        "failed_count",
        "error_message",
        "details",
    )

    list_select_related = (
        "job_source",
        "job_source__company",
    )

    ordering = ("-started_at",)
