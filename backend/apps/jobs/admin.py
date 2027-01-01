
from django.contrib import admin

from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "company",
        "city",
        "state",
        "work_mode",
        "employment_type",
        "is_active",
        "posted_at",
    )

    list_filter = (
        "is_active",
        "work_mode",
        "employment_type",
        "category",
        "country",
        "state",
    )

    search_fields = (
        "title",
        "company__name",
        "city",
        "state",
        "skills",
        "external_job_id",
    )

    readonly_fields = (
        "fingerprint",
        "first_seen_at",
        "last_seen_at",
        "created_at",
        "updated_at",
    )

    autocomplete_fields = ("company", "source")
    date_hierarchy = "posted_at"
    ordering = ("-posted_at",)

    list_per_page = 50
