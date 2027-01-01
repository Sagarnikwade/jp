
from django.contrib import admin

from apps.analytics.models import JobAlert, JobAlertMatch


class JobAlertMatchInline(admin.TabularInline):
    model = JobAlertMatch
    extra = 0
    can_delete = False

    fields = (
        "job",
        "matched_at",
        "notified_at",
    )

    readonly_fields = (
        "job",
        "matched_at",
        "notified_at",
    )


@admin.register(JobAlert)
class JobAlertAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "user",
        "frequency",
        "is_active",
        "last_notified_at",
        "created_at",
    )

    list_filter = (
        "frequency",
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "user__username",
        "user__email",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "last_notified_at",
    )

    inlines = [JobAlertMatchInline]

    ordering = ("-created_at",)


@admin.register(JobAlertMatch)
class JobAlertMatchAdmin(admin.ModelAdmin):

    list_display = (
        "alert",
        "job",
        "matched_at",
        "notified_at",
    )

    list_filter = (
        "matched_at",
        "notified_at",
    )

    search_fields = (
        "alert__name",
        "job__title",
        "alert__user__username",
    )

    readonly_fields = (
        "alert",
        "job",
        "matched_at",
        "notified_at",
    )
