
from datetime import timedelta

import django_filters
from django.db.models import Q, TextField
from django.db.models.functions import Cast
from django.utils import timezone

from apps.jobs.models import Job


class JobFilter(django_filters.FilterSet):

    company = django_filters.NumberFilter(
        field_name="company_id",
    )

    company_name = django_filters.CharFilter(
        field_name="company__name",
        lookup_expr="icontains",
    )

    city = django_filters.CharFilter(
        field_name="city",
        lookup_expr="icontains",
    )

    state = django_filters.CharFilter(
        field_name="state",
        lookup_expr="icontains",
    )

    country = django_filters.CharFilter(
        field_name="country",
        lookup_expr="iexact",
    )

    location = django_filters.CharFilter(
        method="filter_location",
    )

    work_mode = django_filters.CharFilter(
        field_name="work_mode",
        lookup_expr="iexact",
    )

    employment_type = django_filters.CharFilter(
        field_name="employment_type",
        lookup_expr="iexact",
    )

    experience_min = django_filters.NumberFilter(
        method="filter_experience_min",
    )

    experience_max = django_filters.NumberFilter(
        method="filter_experience_max",
    )

    salary_min = django_filters.NumberFilter(
        method="filter_salary_min",
    )

    salary_max = django_filters.NumberFilter(
        method="filter_salary_max",
    )

    category = django_filters.CharFilter(
        field_name="category",
        lookup_expr="icontains",
    )

    skill = django_filters.CharFilter(
        method="filter_skill",
    )

    source_type = django_filters.CharFilter(
        field_name="source__source_type",
        lookup_expr="iexact",
    )

    posted_within_days = django_filters.NumberFilter(
        method="filter_posted_within_days",
    )

    remote_only = django_filters.BooleanFilter(
        method="filter_remote_only",
    )

    def filter_location(self, queryset, name, value):
        return queryset.filter(
            Q(location__icontains=value)
            | Q(city__icontains=value)
            | Q(state__icontains=value)
        )

    def filter_experience_min(self, queryset, name, value):
        return queryset.filter(
            Q(experience_max__gte=value)
            | Q(experience_max__isnull=True)
        )

    def filter_experience_max(self, queryset, name, value):
        return queryset.filter(
            Q(experience_min__lte=value)
            | Q(experience_min__isnull=True)
        )

    def filter_salary_min(self, queryset, name, value):
        return queryset.filter(
            Q(salary_max__gte=value)
            | Q(salary_max__isnull=True)
        )

    def filter_salary_max(self, queryset, name, value):
        return queryset.filter(
            Q(salary_min__lte=value)
            | Q(salary_min__isnull=True)
        )

    def filter_skill(self, queryset, name, value):
        return (
            queryset
            .annotate(
                skills_text=Cast("skills", TextField())
            )
            .filter(
                skills_text__icontains=value
            )
        )

    def filter_posted_within_days(self, queryset, name, value):
        if value is None or value <= 0:
            return queryset.none()

        cutoff = timezone.now() - timedelta(days=value)

        return queryset.filter(
            posted_at__gte=cutoff,
        )

    def filter_remote_only(self, queryset, name, value):
        if value:
            return queryset.filter(
                work_mode="remote",
            )

        return queryset

    class Meta:
        model = Job

        fields = [
            "company",
            "company_name",
            "city",
            "state",
            "country",
            "location",
            "work_mode",
            "employment_type",
            "experience_min",
            "experience_max",
            "salary_min",
            "salary_max",
            "category",
            "skill",
            "source_type",
            "posted_within_days",
            "remote_only",
        ]
