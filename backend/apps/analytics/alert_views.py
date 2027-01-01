
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from apps.analytics.models import JobAlert
from apps.analytics.serializers import JobAlertSerializer


class JobAlertViewSet(viewsets.ModelViewSet):

    serializer_class = JobAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            JobAlert.objects
            .filter(user=self.request.user)
            .order_by("-created_at")
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
