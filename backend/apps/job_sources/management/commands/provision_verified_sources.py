from django.core.management.base import BaseCommand

from apps.companies.models import Company
from apps.job_sources.models import JobSource


VERIFIED_SOURCES = [
    {
        "company": "Accenture",
        "source_type": JobSource.SourceType.WORKDAY,
        "source_name": "Accenture Careers (Workday)",
        "source_url": (
            "https://accenture.wd103.myworkdayjobs.com/AccentureCareers"
        ),
        "is_active": False,
    },
    {
        "company": "PhonePe",
        "source_type": JobSource.SourceType.SMARTRECRUITERS,
        "source_name": "PhonePe Careers (SmartRecruiters)",
        "source_url": "https://jobs.smartrecruiters.com/PHONEPELIMITED",
        "board_token": "PHONEPELIMITED",
    },
    {
        "company": "Cognizant",
        "source_type": JobSource.SourceType.COMPANY_CAREERS,
        "source_name": "Cognizant India Careers (public listings)",
        "source_url": "https://careers.cognizant.com/india-en/jobs/",
    },
    {
        "company": "Razorpay",
        "source_type": JobSource.SourceType.GREENHOUSE,
        "source_name": "Razorpay Careers (Greenhouse)",
        "source_url": (
            "https://job-boards.greenhouse.io/"
            "razorpaysoftwareprivatelimited"
        ),
        "board_token": "razorpaysoftwareprivatelimited",
    },
]


class Command(BaseCommand):
    help = "Create idempotent JobSource rows for verified public job boards."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        for config in VERIFIED_SOURCES:
            company_name = config["company"]
            source_config = {
                key: value
                for key, value in config.items()
                if key != "company"
            }

            try:
                company = Company.objects.get(name=company_name)
            except Company.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipped {company_name}: company is not imported."
                    )
                )
                continue

            source, created = JobSource.objects.get_or_create(
                company=company,
                source_type=source_config["source_type"],
                source_url=source_config["source_url"],
                defaults=source_config,
            )

            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created: {company_name} / "
                        f"{source.get_source_type_display()}"
                    )
                )
            else:
                existing_count += 1
                self.stdout.write(
                    f"Already exists: {company_name} / "
                    f"{source.get_source_type_display()} "
                    f"(left unchanged)"
                )

        self.stdout.write(
            f"Done. Created: {created_count}; already present: "
            f"{existing_count}. Existing source settings were not changed."
        )
