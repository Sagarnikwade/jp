
from django.contrib import admin

from .models import (
    ApplicationStatusHistory,
    JobApplication,
    SavedJob,
)


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ("user", "job", "saved_at")
    search_fields = (
        "user__username",
        "job__title",
        "job__company__name",
    )
    readonly_fields = ("saved_at",)


class ApplicationStatusHistoryInline(admin.TabularInline):
    model = ApplicationStatusHistory
    extra = 0
    readonly_fields = (
        "previous_status",
        "new_status",
        "remarks",
        "changed_at",
    )
    can_delete = False


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "job",
        "status",
        "applied_at",
        "follow_up_date",
    )
    list_filter = (
        "status",
        "applied_at",
    )
    search_fields = (
        "user__username",
        "job__title",
        "job__company__name",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    autocomplete_fields = ("user", "job")
    inlines = [ApplicationStatusHistoryInline]


@admin.register(ApplicationStatusHistory)
class ApplicationStatusHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "application",
        "previous_status",
        "new_status",
        "changed_at",
    )
    list_filter = ("new_status", "changed_at")
    readonly_fields = (
        "application",
        "previous_status",
        "new_status",
        "remarks",
        "changed_at",
    )
