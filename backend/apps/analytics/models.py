
from django.conf import settings
from django.db import models


class JobAlert(models.Model):

    class Frequency(models.TextChoices):
        INSTANT = "instant", "Instant"
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_alerts",
    )

    name = models.CharField(max_length=150)

    keywords = models.JSONField(default=list, blank=True)
    locations = models.JSONField(default=list, blank=True)
    skills = models.JSONField(default=list, blank=True)

    experience_min = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    experience_max = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    work_mode = models.CharField(
        max_length=20,
        blank=True,
        default="",
        choices=[
            ("remote", "Remote"),
            ("hybrid", "Hybrid"),
            ("onsite", "On-site"),
        ],
    )

    frequency = models.CharField(
        max_length=10,
        choices=Frequency.choices,
        default=Frequency.DAILY,
    )

    is_active = models.BooleanField(default=True)

    last_notified_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["user", "is_active"],
                name="job_alert_user_active_idx",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.user}"


class JobAlertMatch(models.Model):

    alert = models.ForeignKey(
        JobAlert,
        on_delete=models.CASCADE,
        related_name="matches",
    )

    job = models.ForeignKey(
        "jobs.Job",
        on_delete=models.CASCADE,
        related_name="alert_matches",
    )
    
    is_read = models.BooleanField(default=False)

    matched_at = models.DateTimeField(auto_now_add=True)

    notified_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-matched_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["alert", "job"],
                name="unique_job_alert_match",
            ),
        ]

        indexes = [
            models.Index(
                fields=["alert", "notified_at"],
                name="alert_match_notify_idx",
            ),
        ]

    def __str__(self):
        return f"{self.alert.name} - {self.job.title}"
