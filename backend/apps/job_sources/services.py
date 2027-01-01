
import connectors

from datetime import timedelta

from django.utils import timezone

from apps.job_sources.models import JobSource, JobSyncHistory
from apps.jobs.services import JobPersistenceService

from connectors.registry import ConnectorRegistry


class JobCollectionService:

    SYNC_INTERVAL_HOURS = 6

    RETRY_DELAYS_MINUTES = {
        1: 15,
        2: 30,
        3: 60,
        4: 120,
    }

    MAX_RETRY_DELAY_MINUTES = 360

    @classmethod
    def get_retry_delay(cls, failure_count):
        return cls.RETRY_DELAYS_MINUTES.get(
            failure_count,
            cls.MAX_RETRY_DELAY_MINUTES,
        )

    @classmethod
    def schedule_retry(cls, job_source, completed_at):
        failure_count = job_source.consecutive_failures + 1
        retry_minutes = cls.get_retry_delay(failure_count)

        job_source.consecutive_failures = failure_count
        job_source.next_sync_at = (
            completed_at + timedelta(minutes=retry_minutes)
        )

        return failure_count, retry_minutes

    @classmethod
    def sync_source(cls, job_source):

        history = JobSyncHistory.objects.create(
            job_source=job_source,
            status=JobSyncHistory.Status.RUNNING,
        )

        sync_started_at = timezone.now()

        try:
            connector = ConnectorRegistry.create(job_source)

            try:
                fetched_jobs = connector.fetch_jobs()
                collection_complete = getattr(
                    connector,
                    "collection_complete",
                    True,
                )
            finally:
                connector.close()

            results = JobPersistenceService.save_jobs(
                job_source=job_source,
                jobs=fetched_jobs,
            )

            completed_at = timezone.now()

            deactivated_count = 0

            # Reconcile only when the collection is complete
            # and contains at least one discovered job.
            if (
                collection_complete
                and results["total"] > 0
                and results["failed"] == 0
            ):
                deactivated_count = (
                    JobPersistenceService.deactivate_stale_jobs(
                        job_source=job_source,
                        sync_started_at=sync_started_at,
                    )
                )

            if results["failed"] or not collection_complete:
                history_status = JobSyncHistory.Status.PARTIAL
            else:
                history_status = JobSyncHistory.Status.SUCCESS

            history.status = history_status
            history.completed_at = completed_at
            history.fetched_count = results["total"]
            history.created_count = results["created"]
            history.updated_count = results["updated"]
            history.failed_count = results["failed"]

            history.details = {
                **results,
                "collection_complete": collection_complete,
                "deactivated_count": deactivated_count,
            }

            error_messages = []
            if results["failed"]:
                error_messages.append(
                    f"{results['failed']} job records failed."
                )
            if not collection_complete:
                error_messages.append(
                    "The connector reported an incomplete collection; "
                    "stale jobs were retained."
                )
            history.error_message = " ".join(error_messages)

            history.save()

            job_source.last_synced_at = completed_at

            if results["failed"]:
                failure_count, retry_minutes = cls.schedule_retry(
                    job_source,
                    completed_at,
                )

                job_source.last_error = history.error_message

            elif not collection_complete:
                job_source.next_sync_at = (
                    completed_at
                    + timedelta(hours=cls.SYNC_INTERVAL_HOURS)
                )
                job_source.consecutive_failures = 0
                job_source.last_error = history.error_message

            else:
                job_source.next_sync_at = (
                    completed_at
                    + timedelta(hours=cls.SYNC_INTERVAL_HOURS)
                )

                job_source.consecutive_failures = 0
                job_source.last_error = ""

            job_source.save(update_fields=[
                "last_synced_at",
                "next_sync_at",
                "consecutive_failures",
                "last_error",
                "updated_at",
            ])

            return {
                "success": (
                    results["failed"] == 0
                    and collection_complete
                ),
                "history_id": history.id,
                "source_id": job_source.id,
                "source_name": job_source.source_name,
                "deactivated_count": deactivated_count,
                "collection_complete": collection_complete,
                **results,
            }

        except Exception as exc:

            completed_at = timezone.now()
            error = str(exc)[:2000]

            history.status = JobSyncHistory.Status.FAILED
            history.completed_at = completed_at
            history.error_message = error
            history.failed_count = 1

            history.save()

            failure_count, retry_minutes = cls.schedule_retry(
                job_source,
                completed_at,
            )

            job_source.last_error = error

            job_source.save(update_fields=[
                "consecutive_failures",
                "last_error",
                "next_sync_at",
                "updated_at",
            ])

            return {
                "success": False,
                "history_id": history.id,
                "source_id": job_source.id,
                "source_name": job_source.source_name,
                "error": error,
                "failure_count": failure_count,
                "retry_after_minutes": retry_minutes,
            }

    @classmethod
    def sync_active_sources(cls):

        current_time = timezone.now()

        sources = (
            JobSource.objects.filter(
                is_active=True,
                next_sync_at__isnull=True,
            )
            |
            JobSource.objects.filter(
                is_active=True,
                next_sync_at__lte=current_time,
            )
        )

        results = []

        for source in sources.select_related("company").distinct():
            results.append(cls.sync_source(source))

        return {
            "total_sources": len(results),
            "successful": sum(
                1 for item in results if item["success"]
            ),
            "failed": sum(
                1 for item in results if not item["success"]
            ),
            "sources": results,
        }
