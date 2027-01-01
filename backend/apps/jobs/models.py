
import hashlib

from django.db import models
from django.utils.text import slugify


class Job(models.Model):

    class WorkMode(models.TextChoices):
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"
        ONSITE = "onsite", "On-site"
        UNKNOWN = "unknown", "Unknown"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full Time"
        PART_TIME = "part_time", "Part Time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"
        TEMPORARY = "temporary", "Temporary"
        UNKNOWN = "unknown", "Unknown"

    class SalaryPeriod(models.TextChoices):
        YEARLY = "yearly", "Yearly"
        MONTHLY = "monthly", "Monthly"
        WEEKLY = "weekly", "Weekly"
        DAILY = "daily", "Daily"
        HOURLY = "hourly", "Hourly"
        UNKNOWN = "unknown", "Unknown"

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="jobs",
    )

    source = models.ForeignKey(
        "job_sources.JobSource",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )

    external_job_id = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    title = models.CharField(max_length=255)

    slug = models.SlugField(
        max_length=300,
        blank=True,
        db_index=True,
    )

    description = models.TextField(blank=True)

    requirements = models.TextField(blank=True)

    responsibilities = models.TextField(blank=True)

    category = models.CharField(
        max_length=100,
        blank=True,
    )

    experience_min = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    experience_max = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    skills = models.JSONField(
        default=list,
        blank=True,
    )

    location = models.CharField(
        max_length=255,
        blank=True,
    )

    city = models.CharField(
        max_length=100,
        blank=True,
    )

    state = models.CharField(
        max_length=100,
        blank=True,
    )

    country = models.CharField(
        max_length=100,
        default="India",
    )

    work_mode = models.CharField(
        max_length=20,
        choices=WorkMode.choices,
        default=WorkMode.UNKNOWN,
    )

    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.UNKNOWN,
    )

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    salary_currency = models.CharField(
        max_length=10,
        default="INR",
    )

    salary_period = models.CharField(
        max_length=20,
        choices=SalaryPeriod.choices,
        default=SalaryPeriod.UNKNOWN,
    )

    application_url = models.URLField(
        max_length=1000,
        blank=True,
    )

    source_url = models.URLField(
        max_length=1000,
        blank=True,
    )

    posted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    is_active = models.BooleanField(default=True)

    first_seen_at = models.DateTimeField(auto_now_add=True)

    last_seen_at = models.DateTimeField(auto_now=True)

    fingerprint = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
    )

    raw_data = models.JSONField(
        default=dict,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-posted_at", "-created_at"]

        indexes = [
            models.Index(
                fields=["is_active", "posted_at"],
                name="job_active_posted_idx",
            ),
            models.Index(
                fields=["company", "is_active"],
                name="job_company_active_idx",
            ),
            models.Index(
                fields=["city", "state"],
                name="job_city_state_idx",
            ),
            models.Index(
                fields=["work_mode", "employment_type"],
                name="job_mode_type_idx",
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["source", "external_job_id"],
                condition=~models.Q(external_job_id=""),
                name="unique_source_external_job",
            ),
        ]

    def save(self, *args, **kwargs):

        if not self.slug:
            base_slug = slugify(self.title)[:250]
            self.slug = base_slug

        fingerprint_data = "|".join([
            str(self.company_id or ""),
            self.title.strip().lower(),
            self.city.strip().lower(),
            self.state.strip().lower(),
            self.country.strip().lower(),
        ])

        self.fingerprint = hashlib.sha256(
            fingerprint_data.encode("utf-8")
        ).hexdigest()

        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        from django.utils import timezone

        return bool(
            self.expires_at
            and self.expires_at < timezone.now()
        )

    def __str__(self):
        return f"{self.title} - {self.company.name}"
