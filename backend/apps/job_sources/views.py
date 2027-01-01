
from rest_framework import filters, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import JobSource
from .serializers import JobSourceSerializer


class JobSourceViewSet(viewsets.ModelViewSet):
    queryset = JobSource.objects.select_related("company").all()
    serializer_class = JobSourceSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "company__name",
        "source_name",
        "source_type",
    ]

    ordering_fields = [
        "created_at",
        "last_synced_at",
        "source_type",
        "company__name",
    ]

    ordering = ["company__name", "source_type"]
