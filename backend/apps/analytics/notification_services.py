
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from apps.analytics.models import JobAlertMatch


class JobAlertNotificationService:

    @classmethod
    def send_alert_notification(cls, alert):

        if not alert.is_active:
            return {
                "success": False,
                "reason": "Alert is inactive.",
            }

        user_email = alert.user.email

        if not user_email:
            return {
                "success": False,
                "reason": "User email address is missing.",
            }

        matches = (
            JobAlertMatch.objects
            .filter(
                alert=alert,
                notified_at__isnull=True,
                job__is_active=True,
            )
            .select_related("job", "job__company")
            .order_by("-matched_at")
        )

        if not matches.exists():
            return {
                "success": True,
                "sent": False,
                "reason": "No new matching jobs.",
            }

        subject = f"New job matches: {alert.name}"

        message_lines = [
            f"Hello {alert.user.get_full_name() or alert.user.username},",
            "",
            f"New jobs matching your alert '{alert.name}':",
            "",
        ]

        for match in matches:
            job = match.job

            message_lines.extend([
                f"Job: {job.title}",
                f"Company: {job.company.name}",
                f"Location: {job.location or job.city or 'Not specified'}",
                f"Work mode: {job.get_work_mode_display()}",
                f"Apply: {job.application_url or 'Application link unavailable'}",
                "",
            ])

        message_lines.extend([
            "Regards,",
            "Personal Job Portal",
        ])

        message = "\n".join(message_lines)

        sent_count = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=False,
        )

        if sent_count == 1:
            notified_at = timezone.now()

            matches.update(
                notified_at=notified_at,
            )

            alert.last_notified_at = notified_at
            alert.save(update_fields=["last_notified_at"])

        return {
            "success": sent_count == 1,
            "sent": sent_count == 1,
            "recipient": user_email,
            "job_count": matches.count(),
        }
