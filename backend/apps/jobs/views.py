
from django.db.models import Q, Case, When, IntegerField

from rest_framework import filters, viewsets
from rest_framework.permissions import IsAuthenticated

from django_filters.rest_framework import DjangoFilterBackend

from apps.jobs.models import Job
from apps.jobs.serializers import JobSerializer
from apps.jobs.filters import JobFilter


class JobViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = JobSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_class = JobFilter

    search_fields = [
        "title",
        "description",
        "requirements",
        "responsibilities",
        "skills",
        "company__name",
        "location",
        "city",
        "state",
        "category",
    ]

    ordering_fields = [
        "posted_at",
        "created_at",
        "salary_min",
        "salary_max",
        "title",
        "company__name",
        "experience_min",
    ]

    ordering = [
        "-posted_at",
        "-created_at",
    ]

    def get_queryset(self):

        queryset = Job.objects.filter(
            is_active=True,
            company__is_active=True,
        ).select_related(
            "company",
            "source",
        )

        search_query = self.request.query_params.get(
            "search",
            "",
        ).strip()

        if search_query:
            queryset = queryset.annotate(
                relevance=Case(
                    When(
                        title__icontains=search_query,
                        then=3,
                    ),
                    When(
                        company__name__icontains=search_query,
                        then=2,
                    ),
                    When(
                        skills__icontains=search_query,
                        then=1,
                    ),
                    default=0,
                    output_field=IntegerField(),
                )
            ).order_by(
                "-relevance",
                "-posted_at",
                "-created_at",
            )

        return queryset.distinct()
