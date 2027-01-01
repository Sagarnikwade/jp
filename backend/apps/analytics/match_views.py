
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.analytics.models import JobAlertMatch
from apps.analytics.serializers import JobAlertMatchSerializer


class JobAlertMatchViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = JobAlertMatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = (
            JobAlertMatch.objects
            .filter(
                alert__user=self.request.user,
                job__is_active=True,
            )
            .select_related(
                "alert",
                "job",
                "job__company",
                "job__source",
            )
            .order_by("-matched_at")
        )

        alert_id = self.request.query_params.get("alert")

        if alert_id:
            queryset = queryset.filter(alert_id=alert_id)

        notification_status = self.request.query_params.get(
            "notification_status"
        )

        if notification_status == "sent":
            queryset = queryset.filter(notified_at__isnull=False)

        elif notification_status == "pending":
            queryset = queryset.filter(notified_at__isnull=True)

        read_status = self.request.query_params.get("is_read")

        if read_status == "true":
            queryset = queryset.filter(is_read=True)

        elif read_status == "false":
            queryset = queryset.filter(is_read=False)

        return queryset

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        match = self.get_object()

        if not match.is_read:
            match.is_read = True
            match.save(update_fields=["is_read"])

        return Response(
            {
                "success": True,
                "message": "Job match marked as read.",
                "match_id": match.id,
                "is_read": match.is_read,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        updated_count = self.get_queryset().filter(
            is_read=False
        ).update(is_read=True)

        return Response(
            {
                "success": True,
                "message": "All matching jobs marked as read.",
                "updated_count": updated_count,
            },
            status=status.HTTP_200_OK,
        )
