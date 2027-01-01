
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.analytics.models import JobAlert
from apps.analytics.alert_services import JobAlertMatchingService
from apps.analytics.notification_services import (
    JobAlertNotificationService,
)


def is_notification_due(alert, current_time):
    if alert.last_notified_at is None:
        return True

    intervals = {
        JobAlert.Frequency.INSTANT: timedelta(minutes=10),
        JobAlert.Frequency.DAILY: timedelta(days=1),
        JobAlert.Frequency.WEEKLY: timedelta(days=7),
    }

    interval = intervals.get(alert.frequency)

    if interval is None:
        return False

    return current_time >= alert.last_notified_at + interval


@shared_task(
    bind=True,
    name="analytics.match_all_job_alerts",
    max_retries=3,
    default_retry_delay=60,
)
def match_all_job_alerts(self):
    try:
        return JobAlertMatchingService.match_all_active_alerts()
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="analytics.match_single_job_alert",
    max_retries=3,
    default_retry_delay=60,
)
def match_single_job_alert(self, alert_id):
    try:
        alert = JobAlert.objects.get(
            id=alert_id,
            is_active=True,
        )

        return JobAlertMatchingService.process_alert(alert)

    except JobAlert.DoesNotExist:
        return {
            "success": False,
            "error": f"Active job alert {alert_id} not found.",
        }

    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="analytics.send_due_job_alert_notifications",
    max_retries=3,
    default_retry_delay=60,
)
def send_due_job_alert_notifications(self):
    current_time = timezone.now()

    alerts = JobAlert.objects.filter(
        is_active=True,
    ).select_related("user")

    results = []

    for alert in alerts:
        if not is_notification_due(alert, current_time):
            continue

        try:
            result = (
                JobAlertNotificationService
                .send_alert_notification(alert)
            )

            results.append({
                "alert_id": alert.id,
                **result,
            })

        except Exception as exc:
            results.append({
                "alert_id": alert.id,
                "success": False,
                "error": str(exc),
            })

    return {
        "processed_alerts": len(results),
        "results": results,
    }
