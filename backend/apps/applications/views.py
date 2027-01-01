
from django.db import transaction
from django.utils import timezone

from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import (
    ApplicationStatusHistory,
    JobApplication,
    SavedJob,
)
from .serializers import (
    JobApplicationSerializer,
    SavedJobSerializer,
)


class SavedJobViewSet(viewsets.ModelViewSet):
    serializer_class = SavedJobSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return SavedJob.objects.filter(
            user=self.request.user
        ).select_related(
            "job",
            "job__company",
        )


def perform_create(self, serializer):
    application = serializer.save(user=self.request.user)

    ApplicationStatusHistory.objects.create(
        application=application,
        previous_status="",
        new_status=application.status,
        remarks="Application tracking created",
    )



class JobApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = JobApplicationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "job__title",
        "job__company__name",
        "contact_person",
    ]

    ordering_fields = [
        "applied_at",
        "updated_at",
        "status",
    ]

    ordering = ["-applied_at"]

    def get_queryset(self):
        queryset = JobApplication.objects.filter(
            user=self.request.user
        ).select_related(
            "job",
            "job__company",
        ).prefetch_related("status_history")

        application_status = self.request.query_params.get("status")

        if application_status:
            queryset = queryset.filter(status=application_status)

        return queryset

    def perform_create(self, serializer):
        application = serializer.save()

        ApplicationStatusHistory.objects.create(
            application=application,
            previous_status="",
            new_status=application.status,
            remarks="Application tracking created.",
        )

    def perform_update(self, serializer):
        with transaction.atomic():
            old_application = self.get_object()
            previous_status = old_application.status

            application = serializer.save()

            if previous_status != application.status:
                ApplicationStatusHistory.objects.create(
                    application=application,
                    previous_status=previous_status,
                    new_status=application.status,
                    remarks="Application status updated.",
                )

    @action(detail=True, methods=["post"])
    def update_status(self, request, pk=None):
        application = self.get_object()

        new_status = request.data.get("status")
        remarks = request.data.get("remarks", "")

        valid_statuses = JobApplication.Status.values

        if new_status not in valid_statuses:
            raise ValidationError({
                "status": "Invalid application status."
            })

        with transaction.atomic():
            previous_status = application.status

            application.status = new_status
            application.save(update_fields=["status", "updated_at"])

            if previous_status != new_status:
                ApplicationStatusHistory.objects.create(
                    application=application,
                    previous_status=previous_status,
                    new_status=new_status,
                    remarks=remarks,
                )

        return Response(
            JobApplicationSerializer(
                application,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )
