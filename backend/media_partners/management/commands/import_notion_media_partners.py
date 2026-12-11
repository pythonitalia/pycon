import csv

from django.core.management.base import BaseCommand
from django.db import transaction

from conferences.models import Conference
from media_partners.notion_import import import_notion_rows


class Command(BaseCommand):
    help = "Import a CSV export of a Notion media partners database."

    def add_arguments(self, parser):
        parser.add_argument("conference", help="Conference code, e.g. pycon2026.")
        parser.add_argument("csv_file")
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be imported without saving anything.",
        )

    def handle(self, conference, csv_file, dry_run, **options):
        conference = Conference.objects.get(code=conference)
        with open(csv_file, encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))

        with transaction.atomic():
            report = import_notion_rows(conference, rows)
            if dry_run:
                transaction.set_rollback(True)

        for line in sorted(report):
            self.stdout.write(line)
