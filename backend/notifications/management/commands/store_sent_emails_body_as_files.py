from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db.models import Q

from notifications.models import SentEmail


class Command(BaseCommand):
    help = "Stores as files the sent emails bodies that are only in the database."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=100)

    def handle(self, *args, **options):
        sent_emails = (
            SentEmail.objects.filter(
                Q(body_file__isnull=True) | Q(body_file=""),
                db_body__isnull=False,
            )
            .only("id", "db_body", "body_file")
            .order_by("id")
        )
        last_id = 0
        total = 0

        while batch := list(
            sent_emails.filter(id__gt=last_id)[: options["batch_size"]]
        ):
            for sent_email in batch:
                sent_email.body_file.save(
                    "body.html",
                    ContentFile(sent_email.db_body.encode("utf-8")),
                    save=False,
                )
                SentEmail.objects.filter(id=sent_email.id).update(
                    body_file=sent_email.body_file.name
                )

            last_id = batch[-1].id
            total += len(batch)
            self.stdout.write(f"Stored {total} sent emails bodies")

        self.stdout.write(
            self.style.SUCCESS("All sent emails bodies are stored as files")
        )
