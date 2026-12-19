from django.core.management import call_command

from notifications.models import SentEmail
from notifications.tests.factories import SentEmailFactory


def test_store_sent_emails_body_as_files():
    null_file_email = SentEmailFactory(db_body="<p>Città</p>")
    SentEmail.objects.filter(id=null_file_email.id).update(body_file=None)
    empty_file_email = SentEmailFactory(body_file=None, db_body="<p>Second</p>")
    stored_email = SentEmailFactory(db_body="<p>Stored</p>")
    stored_email_body_name = stored_email.body_file.name

    call_command("store_sent_emails_body_as_files", batch_size=1)

    stored_bodies = []
    for database_email in [null_file_email, empty_file_email]:
        database_email.refresh_from_db()
        stored_bodies.append(database_email.body_file.read().decode("utf-8"))

    stored_email.refresh_from_db()

    assert stored_bodies == ["<p>Città</p>", "<p>Second</p>"]
    assert stored_email.body_file.name == stored_email_body_name
