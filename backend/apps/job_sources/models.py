
from django.db import models

from apps.companies.models import Company


class JobSource(models.Model):

    class SourceType(models.TextChoices):
        WORKDAY = "workday", "Workday"
        SUCCESSFACTORS = "successfactors", "SAP SuccessFactors"
        GREENHOUSE = "greenhouse", "Greenhouse"
        LEVER = "lever", "Lever"
        ASHBY = "ashby", "Ashby"
        ORACLE = "oracle", "Oracle Recruiting"
        SMARTRECRUITERS = "smartrecruiters", "SmartRecruiters"
        WORKABLE = "workable", "Workable"
        ICIMS = "icims", "iCIMS"
        JOBVITE = "jobvite", "Jobvite"
        TALEO = "taleo", "Oracle Taleo"
        COMPANY_CAREERS = "company_careers", "Company Careers"

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="job_sources",
    )

    source_type = models.CharField(
        max_length=30,
        choices=SourceType.choices,
    )

    source_name = models.CharField(
        max_length=200,
    )

    source_url = models.URLField(
        max_length=1000,
    )

    tenant_id = models.CharField(
        max_length=255,
        blank=True,
    )

    board_token = models.CharField(
        max_length=255,
        blank=True,
    )

    api_endpoint = models.URLField(
        max_length=1000,
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    last_synced_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    next_sync_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    consecutive_failures = models.PositiveIntegerField(
        default=0,
    )

    last_error = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = [
            "company__name",
            "source_type",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "company",
                    "source_type",
                    "source_url",
                ],
                name="unique_company_job_source",
            )
        ]

        indexes = [
            models.Index(
                fields=["is_active", "next_sync_at"],
                name="source_active_next_idx",
            ),
            models.Index(
                fields=["source_type"],
                name="source_type_idx",
            ),
        ]

    def __str__(self):
        return (
            f"{self.company.name} - "
            f"{self.get_source_type_display()}"
        )


class JobSyncHistory(models.Model):

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        PARTIAL = "partial", "Partial Success"
        FAILED = "failed", "Failed"

    job_source = models.ForeignKey(
        JobSource,
        on_delete=models.CASCADE,
        related_name="sync_history",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RUNNING,
    )

    started_at = models.DateTimeField(
        auto_now_add=True,
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    fetched_count = models.PositiveIntegerField(
        default=0,
    )

    created_count = models.PositiveIntegerField(
        default=0,
    )

    updated_count = models.PositiveIntegerField(
        default=0,
    )

    failed_count = models.PositiveIntegerField(
        default=0,
    )

    error_message = models.TextField(
        blank=True,
    )

    details = models.JSONField(
        default=dict,
        blank=True,
    )

    class Meta:
        ordering = ["-started_at"]

        indexes = [
            models.Index(
                fields=["job_source", "-started_at"],
                name="sync_source_date_idx",
            ),
            models.Index(
                fields=["status"],
                name="sync_status_idx",
            ),
        ]

    def __str__(self):
        return (
            f"{self.job_source} - "
            f"{self.status} - "
            f"{self.started_at}"
        )
