
from celery import shared_task

from apps.job_sources.models import JobSource
from apps.job_sources.services import JobCollectionService


@shared_task(
    bind=True,
    name="job_sources.sync_all_sources",
)
def sync_all_sources(self):
    return JobCollectionService.sync_active_sources()


@shared_task(
    bind=True,
    name="job_sources.sync_single_source",
)
def sync_single_source(self, source_id):
    try:
        job_source = JobSource.objects.select_related(
            "company"
        ).get(
            id=source_id,
            is_active=True,
        )

    except JobSource.DoesNotExist:
        return {
            "success": False,
            "error": f"Active job source {source_id} not found.",
        }

    return JobCollectionService.sync_source(job_source)
