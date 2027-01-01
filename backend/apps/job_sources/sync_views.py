
from celery import current_app
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from apps.job_sources.models import JobSource
from apps.job_sources.tasks import (
    sync_all_sources,
    sync_single_source,
)


class SyncSingleSourceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, source_id):
        try:
            source = JobSource.objects.get(
                id=source_id,
                is_active=True,
            )
        except JobSource.DoesNotExist:
            return Response(
                {"error": "Active job source not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        task = sync_single_source.delay(source.id)

        return Response(
            {
                "message": "Job collection queued successfully.",
                "source_id": source.id,
                "source_name": source.source_name,
                "task_id": task.id,
                "status": "queued",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class SyncAllSourcesView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        task = sync_all_sources.delay()

        return Response(
            {
                "message": "Job collection for all active sources queued.",
                "task_id": task.id,
                "status": "queued",
            },
            status=status.HTTP_202_ACCEPTED,
        )
