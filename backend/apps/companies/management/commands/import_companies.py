
import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.companies.models import Company


class Command(BaseCommand):
    help = "Import companies from a CSV file"

    def add_arguments(self, parser):
        parser.add_argument(
            "csv_file",
            type=str,
            help="Path to companies CSV file",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        csv_path = Path(options["csv_file"])

        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        created_count = 0
        updated_count = 0
        skipped_count = 0

        with csv_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {"name", "careers_url"}

            if not required_columns.issubset(reader.fieldnames or []):
                raise CommandError(
                    "CSV must contain name and careers_url columns."
                )

            for row in reader:
                name = (row.get("name") or "").strip()
                careers_url = (row.get("careers_url") or "").strip()

                if not name:
                    skipped_count += 1
                    continue

                company, created = Company.objects.get_or_create(
                    name=name,
                    defaults={
                        "careers_url": careers_url,
                        "country": "India",
                        "industry": "Information Technology",
                    },
                )

                if created:
                    created_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f"Created: {name}")
                    )

                elif careers_url and not company.careers_url:
                    company.careers_url = careers_url
                    company.save(update_fields=["careers_url", "updated_at"])
                    updated_count += 1

                    self.stdout.write(
                        self.style.WARNING(f"Updated: {name}")
                    )

                else:
                    skipped_count += 1

        self.stdout.write("\nImport completed!")
        self.stdout.write(f"Created: {created_count}")
        self.stdout.write(f"Updated: {updated_count}")
        self.stdout.write(f"Skipped: {skipped_count}")
        self.stdout.write(
            f"Total processed: {created_count + updated_count + skipped_count}"
        )
