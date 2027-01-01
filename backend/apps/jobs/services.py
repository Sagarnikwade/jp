
from datetime import datetime

from django.utils import timezone

from apps.jobs.models import Job


class JobPersistenceService:

    @staticmethod
    def parse_date(value):
        if not value:
            return None

        if isinstance(value, datetime):
            parsed = value
        else:
            try:
                parsed = datetime.fromisoformat(
                    str(value).replace("Z", "+00:00")
                )
            except (ValueError, TypeError):
                return None

        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(
                parsed,
                timezone.get_current_timezone(),
            )

        return parsed

    @staticmethod
    def normalize_data(data):
        return {
            "title": data.get("title", ""),
            "description": data.get("description", ""),
            "requirements": data.get("requirements", ""),
            "responsibilities": data.get("responsibilities", ""),
            "category": data.get("category", ""),
            "experience_min": data.get("experience_min"),
            "experience_max": data.get("experience_max"),
            "skills": data.get("skills", []),
            "location": data.get("location", ""),
            "city": data.get("city", ""),
            "state": data.get("state", ""),
            "country": data.get("country", "India"),
            "work_mode": data.get("work_mode", "unknown"),
            "employment_type": data.get(
                "employment_type",
                "unknown",
            ),
            "salary_min": data.get("salary_min"),
            "salary_max": data.get("salary_max"),
            "salary_currency": data.get("salary_currency", "INR"),
            "salary_period": data.get("salary_period", "unknown"),
            "application_url": data.get("application_url", ""),
            "source_url": data.get("source_url", ""),
            "posted_at": JobPersistenceService.parse_date(
                data.get("posted_at")
            ),
            "expires_at": JobPersistenceService.parse_date(
                data.get("expires_at")
            ),
            "is_active": data.get("is_active", True),
            "last_seen_at": timezone.now(),
            "raw_data": data.get("raw_data", {}),
        }

    @classmethod
    def save_job(cls, job_source, data):
        external_job_id = str(
            data.get("external_job_id") or ""
        ).strip()

        if not external_job_id:
            raise ValueError("external_job_id is required.")

        defaults = cls.normalize_data(data)

        job, created = Job.objects.update_or_create(
            source=job_source,
            external_job_id=external_job_id,
            defaults={
                "company": job_source.company,
                **defaults,
            },
        )

        return job, created

    @classmethod
    def save_jobs(cls, job_source, jobs):
        created_count = 0
        updated_count = 0
        failed_count = 0
        errors = []

        for data in jobs:
            try:
                _, created = cls.save_job(
                    job_source=job_source,
                    data=data,
                )

                if created:
                    created_count += 1
                else:
                    updated_count += 1

            except Exception as exc:
                failed_count += 1
                errors.append({
                    "external_job_id": data.get(
                        "external_job_id"
                    ),
                    "error": str(exc)[:1000],
                })

        return {
            "total": len(jobs),
            "created": created_count,
            "updated": updated_count,
            "failed": failed_count,
            "errors": errors,
        }

    @staticmethod
    def deactivate_stale_jobs(job_source, sync_started_at):
        stale_jobs = Job.objects.filter(
            source=job_source,
            is_active=True,
            last_seen_at__lt=sync_started_at,
        )

        deactivated_count = stale_jobs.update(
            is_active=False,
        )

        return deactivated_count
