
from django.db import transaction
from django.db.models import Q, TextField
from django.db.models.functions import Cast

from apps.analytics.models import JobAlert, JobAlertMatch
from apps.jobs.models import Job


class JobAlertMatchingService:

    @classmethod
    def match_jobs(cls, alert):

        if not alert.is_active:
            return Job.objects.none()

        queryset = Job.objects.filter(
            is_active=True,
            company__is_active=True,
        ).select_related(
            "company",
            "source",
        )

        keyword_query = Q()

        for keyword in alert.keywords:
            keyword = keyword.strip()

            if keyword:
                keyword_query |= (
                    Q(title__icontains=keyword)
                    | Q(description__icontains=keyword)
                    | Q(category__icontains=keyword)
                )

        if alert.keywords:
            queryset = queryset.filter(keyword_query)

        location_query = Q()

        for location in alert.locations:
            location = location.strip()

            if location:
                location_query |= (
                    Q(location__icontains=location)
                    | Q(city__icontains=location)
                    | Q(state__icontains=location)
                )

        if alert.locations:
            queryset = queryset.filter(location_query)

        if alert.skills:
            queryset = queryset.annotate(
                skills_text=Cast("skills", TextField())
            )

            skill_query = Q()

            for skill in alert.skills:
                skill = skill.strip()

                if skill:
                    skill_query |= Q(
                        skills_text__icontains=skill
                    )

            queryset = queryset.filter(skill_query)

        if alert.experience_min is not None:
            queryset = queryset.filter(
                Q(experience_max__gte=alert.experience_min)
                | Q(experience_max__isnull=True)
            )

        if alert.experience_max is not None:
            queryset = queryset.filter(
                Q(experience_min__lte=alert.experience_max)
                | Q(experience_min__isnull=True)
            )

        if alert.work_mode:
            queryset = queryset.filter(
                work_mode=alert.work_mode
            )

        return queryset.distinct().order_by(
            "-posted_at",
            "-created_at",
        )

    @classmethod
    def save_matches(cls, alert, matching_jobs):

        new_matches = []

        with transaction.atomic():

            for job in matching_jobs:

                match, created = JobAlertMatch.objects.get_or_create(
                    alert=alert,
                    job=job,
                )

                if created:
                    new_matches.append(match.id)

        return new_matches

    @classmethod
    def process_alert(cls, alert):

        if not alert.is_active:
            return {
                "alert_id": alert.id,
                "success": False,
                "reason": "Alert is inactive.",
            }

        matching_jobs = cls.match_jobs(alert)

        new_match_ids = cls.save_matches(
            alert=alert,
            matching_jobs=matching_jobs,
        )

        return {
            "alert_id": alert.id,
            "alert_name": alert.name,
            "success": True,
            "total_matching_jobs": matching_jobs.count(),
            "new_matches": len(new_match_ids),
            "new_match_ids": new_match_ids,
        }

    @classmethod
    def match_all_active_alerts(cls):

        alerts = JobAlert.objects.filter(
            is_active=True
        ).select_related("user")

        results = []

        for alert in alerts:
            results.append(
                cls.process_alert(alert)
            )

        return {
            "processed_alerts": len(results),
            "total_matching_jobs": sum(
                result.get("total_matching_jobs", 0)
                for result in results
            ),
            "total_new_matches": sum(
                result.get("new_matches", 0)
                for result in results
            ),
            "results": results,
        }
