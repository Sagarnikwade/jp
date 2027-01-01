
from django.contrib import admin

from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "industry",
        "country",
        "is_active",
        "updated_at",
    )
    search_fields = (
        "name",
        "headquarters",
        "industry",
    )
    list_filter = (
        "industry",
        "country",
        "is_active",
    )
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)
