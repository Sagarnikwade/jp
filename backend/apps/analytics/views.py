
from django.db.models import Count

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.analytics.models import JobAlertMatch
from apps.companies.models import Company
from apps.job_sources.models import JobSource
from apps.jobs.models import Job
from apps.jobs.serializers import JobSerializer
from apps.applications.models import SavedJob, JobApplication
from apps.applications.serializers import JobApplicationSerializer


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        active_jobs = Job.objects.filter(
            is_active=True,
            company__is_active=True,
        )

        user_applications = JobApplication.objects.filter(
            user=user
        )

        user_saved_jobs = SavedJob.objects.filter(
            user=user
        )

        user_alert_matches = JobAlertMatch.objects.filter(
            alert__user=user,
            job__is_active=True,
            job__company__is_active=True,
        )

        unread_matches = user_alert_matches.filter(
            is_read=False
        ).count()

        read_matches = user_alert_matches.filter(
            is_read=True
        ).count()

        applications_by_status = (
            user_applications
            .values("status")
            .annotate(total=Count("id"))
            .order_by("status")
        )

        jobs_by_work_mode = (
            active_jobs
            .values("work_mode")
            .annotate(total=Count("id"))
            .order_by("work_mode")
        )

        recent_jobs = (
            active_jobs
            .select_related("company", "source")
            .order_by("-posted_at", "-created_at")[:5]
        )

        recent_applications = (
            user_applications
            .select_related("job", "job__company")
            .order_by("-updated_at")[:5]
        )

        data = {
            "overview": {
                "total_active_jobs": active_jobs.count(),

                "total_companies": Company.objects.filter(
                    is_active=True
                ).count(),

                "total_active_sources": JobSource.objects.filter(
                    is_active=True
                ).count(),

                "total_saved_jobs": user_saved_jobs.count(),

                "total_applications": user_applications.count(),

                "total_job_alert_matches": user_alert_matches.count(),

                "unread_matches": unread_matches,

                "read_matches": read_matches,
            },

            "applications_by_status": list(
                applications_by_status
            ),

            "jobs_by_work_mode": list(
                jobs_by_work_mode
            ),

            "recent_jobs": JobSerializer(
                recent_jobs,
                many=True,
                context={"request": request},
            ).data,

            "recent_applications": JobApplicationSerializer(
                recent_applications,
                many=True,
                context={"request": request},
            ).data,
        }

        return Response(data)
