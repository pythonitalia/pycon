from submissions.models import Submission, SubmissionCoSpeaker
from submissions.tests.factories import SubmissionCoSpeakerFactory, SubmissionFactory
from users.tests.factories import UserFactory
import pytest
from django.db import IntegrityError, transaction
from pytest import mark

from i18n.strings import LazyI18nString

pytestmark = mark.django_db


def test_slug_is_not_regenerated_when_changing_title():
    submission = SubmissionFactory(title=LazyI18nString({"en": "hello", "it": "hell"}))
    assert submission.slug == "hello"

    submission.title = LazyI18nString({"en": "ciao", "it": "cia"})
    submission.save()

    submission.refresh_from_db()

    assert submission.slug == "hello"

    submission.slug = ""
    submission.save(update_fields=["title"])

    submission.refresh_from_db()

    assert submission.slug == "ciao"


def test_current_or_pending_status_returns_pending_if_set():
    submission = SubmissionFactory(
        status=Submission.STATUS.proposed,
        pending_status=Submission.STATUS.accepted,
    )

    assert submission.current_or_pending_status == Submission.STATUS.accepted


def test_current_or_pending_status_returns_current_if_pending_none():
    submission = SubmissionFactory(
        status=Submission.STATUS.rejected,
        pending_status=None,
    )

    assert submission.current_or_pending_status == Submission.STATUS.rejected


def test_pending_status_not_automatically_synced():
    submission = SubmissionFactory(
        status=Submission.STATUS.proposed,
        pending_status=Submission.STATUS.accepted,
    )

    submission.status = Submission.STATUS.rejected
    submission.save(update_fields=["status"])

    submission.refresh_from_db()

    assert submission.status == Submission.STATUS.rejected
    assert (
        submission.pending_status == Submission.STATUS.accepted
    )  # Should remain unchanged


def test_co_speaker_email_keeps_its_case_and_links_existing_account():
    user = UserFactory(email="co-speaker@example.org")

    co_speaker = SubmissionCoSpeaker.objects.create(
        submission=SubmissionFactory(), email=" Co-Speaker@Example.org "
    )

    assert co_speaker.email == "Co-Speaker@Example.org"
    assert co_speaker.user == user


def test_co_speaker_email_is_unique_per_submission_ignoring_case():
    co_speaker = SubmissionCoSpeakerFactory(user=None, email="ester@example.org")
    SubmissionCoSpeakerFactory(user=None, email="Ester@Example.org")

    with pytest.raises(IntegrityError), transaction.atomic():
        SubmissionCoSpeakerFactory(
            submission=co_speaker.submission, user=None, email="Ester@Example.org"
        )


@mark.parametrize(
    ("new_email", "expected_user", "stays_accepted"),
    [
        ("linked@example.org", "linked", True),
        ("Linked@Example.org", "linked", True),
        ("Other@Example.org", "other", False),
        ("nobody@example.org", None, False),
    ],
)
def test_co_speaker_user_and_acceptance_follow_email_changes(
    new_email, expected_user, stays_accepted
):
    users = {
        "linked": UserFactory(email="linked-account@example.org"),
        "other": UserFactory(email="other@example.org"),
    }
    co_speaker = SubmissionCoSpeakerFactory(
        user=users["linked"], email="linked@example.org", invited=True, accepted=True
    )

    co_speaker.email = new_email
    co_speaker.save()

    co_speaker.refresh_from_db()
    assert co_speaker.user == users.get(expected_user)
    assert (co_speaker.accepted_at is not None) is stays_accepted
    assert (co_speaker.invited_at is not None) is stays_accepted


def test_soft_deleted_co_speaker_is_hidden_and_cascades_on_submission_delete():
    submission = SubmissionFactory()
    active = SubmissionCoSpeakerFactory(submission=submission, accepted=True)
    removed = SubmissionCoSpeakerFactory(
        submission=submission, accepted=True, removed=True
    )

    assert list(submission.co_speakers.all()) == [active]
    assert submission.accepted_co_speakers == [active]
    assert list(SubmissionCoSpeaker.all_objects.filter(submission=submission)) == [
        active,
        removed,
    ]

    submission.delete()
    assert not SubmissionCoSpeaker.all_objects.filter(pk=removed.pk).exists()
