from unittest.mock import call
from django.contrib.admin.sites import AdminSite
from conferences.tests.factories import ConferenceFactory
from notifications.tests.factories import EmailTemplateFactory
from notifications.models import EmailTemplateIdentifier, SentEmail
import pytest
from submissions.admin import (
    SubmissionCoSpeakerInline,
    apply_and_notify_status_change,
    send_proposal_in_waiting_list_email_action,
    send_proposal_rejected_email_action,
)
from submissions.models import Submission, SubmissionCoSpeaker
from submissions.tests.factories import SubmissionCoSpeakerFactory, SubmissionFactory

pytestmark = pytest.mark.django_db


def test_send_proposal_rejected_email_action(rf, mocker):
    mock_task = mocker.patch("submissions.admin.send_proposal_rejected_email")
    mocker.patch("submissions.admin.messages")

    submission = SubmissionFactory(status=Submission.STATUS.rejected)
    submission_2 = SubmissionFactory(
        conference=submission.conference, status=Submission.STATUS.rejected
    )
    SubmissionFactory(
        conference=submission.conference, status=Submission.STATUS.waiting_list
    )

    send_proposal_rejected_email_action(
        None, rf.post("/"), queryset=Submission.objects.all()
    )

    assert mock_task.delay.call_count == 2
    mock_task.delay.assert_has_calls(
        [
            call(submission.id),
            call(submission_2.id),
        ],
        any_order=True,
    )


def test_send_proposal_in_waiting_list_email_action(rf, mocker):
    mock_task = mocker.patch("submissions.admin.send_proposal_in_waiting_list_email")
    mocker.patch("submissions.admin.messages")

    submission = SubmissionFactory(status=Submission.STATUS.waiting_list)
    SubmissionFactory(
        conference=submission.conference, status=Submission.STATUS.accepted
    )
    SubmissionFactory(
        conference=submission.conference, status=Submission.STATUS.rejected
    )

    send_proposal_in_waiting_list_email_action(
        None, rf.post("/"), queryset=Submission.objects.all()
    )

    assert mock_task.delay.call_count == 1
    mock_task.delay.assert_has_calls(
        [
            call(submission.id),
        ],
        any_order=True,
    )


def test_apply_and_notify_status_change(rf, mocker):
    mocker.patch("submissions.admin.messages")

    conference = ConferenceFactory()
    proposal_accepted_template = EmailTemplateFactory(
        identifier=EmailTemplateIdentifier.proposal_accepted,
        conference=conference,
    )
    proposal_rejected_template = EmailTemplateFactory(
        identifier=EmailTemplateIdentifier.proposal_rejected,
        conference=conference,
    )
    proposal_in_waiting_list_template = EmailTemplateFactory(
        identifier=EmailTemplateIdentifier.proposal_in_waiting_list,
        conference=conference,
    )

    accepted_submission = SubmissionFactory(
        conference=conference,
        status=Submission.STATUS.proposed,
        pending_status=Submission.STATUS.accepted,
        speaker__full_name="Marco",
    )

    rejected_submission = SubmissionFactory(
        conference=conference,
        status=Submission.STATUS.proposed,
        pending_status=Submission.STATUS.rejected,
        speaker__full_name="Jane",
    )

    waiting_list_proposal = SubmissionFactory(
        conference=conference,
        status=Submission.STATUS.proposed,
        pending_status=Submission.STATUS.waiting_list,
        speaker__full_name="John",
    )

    apply_and_notify_status_change(
        None,
        rf.post("/"),
        queryset=Submission.objects.filter(status=Submission.STATUS.proposed),
    )

    accepted_submission.refresh_from_db()
    rejected_submission.refresh_from_db()
    waiting_list_proposal.refresh_from_db()

    assert accepted_submission.status == Submission.STATUS.accepted
    assert accepted_submission.pending_status is None
    assert rejected_submission.status == Submission.STATUS.rejected
    assert rejected_submission.pending_status is None
    assert waiting_list_proposal.status == Submission.STATUS.waiting_list
    assert waiting_list_proposal.pending_status is None

    assert SentEmail.objects.filter(
        recipient=accepted_submission.speaker,
        email_template=proposal_accepted_template,
        conference=conference,
        placeholders={
            "conference_name": conference.name.localize("en"),
            "proposal_title": accepted_submission.title.localize("en"),
            "proposal_type": accepted_submission.type.name,
            "speaker_name": "Marco",
        },
    ).exists()

    assert SentEmail.objects.filter(
        recipient=rejected_submission.speaker,
        email_template=proposal_rejected_template,
        conference=conference,
        placeholders={
            "conference_name": conference.name.localize("en"),
            "proposal_title": rejected_submission.title.localize("en"),
            "proposal_type": rejected_submission.type.name,
            "speaker_name": "Jane",
        },
    ).exists()

    assert SentEmail.objects.filter(
        recipient=waiting_list_proposal.speaker,
        email_template=proposal_in_waiting_list_template,
        conference=conference,
        placeholders={
            "conference_name": conference.name.localize("en"),
            "proposal_title": waiting_list_proposal.title.localize("en"),
            "proposal_type": waiting_list_proposal.type.name,
            "speaker_name": "John",
        },
    ).exists()


@pytest.mark.parametrize(
    ("new_emails", "is_valid"),
    [
        (["Co-Speaker@Example.org"], False),
        (["other@example.org"], True),
        (["new@example.org", "New@Example.org"], False),
    ],
)
def test_co_speaker_inline_compares_emails_ignoring_case(
    rf, admin_superuser, new_emails, is_valid
):
    co_speaker = SubmissionCoSpeakerFactory(user=None, email="co-speaker@example.org")
    submission = co_speaker.submission
    request = rf.post("/")
    request.user = admin_superuser
    formset_class = SubmissionCoSpeakerInline(Submission, AdminSite()).get_formset(
        request, submission
    )
    prefix = formset_class.get_default_prefix()

    formset = formset_class(
        data={
            f"{prefix}-TOTAL_FORMS": str(1 + len(new_emails)),
            f"{prefix}-INITIAL_FORMS": "1",
            f"{prefix}-0-id": co_speaker.id,
            f"{prefix}-0-submission": submission.id,
            f"{prefix}-0-email": co_speaker.email,
            **{
                f"{prefix}-{index}-{field}": value
                for index, email in enumerate(new_emails, start=1)
                for field, value in (("submission", submission.id), ("email", email))
            },
        },
        instance=submission,
    )

    assert formset.is_valid() is is_valid


def test_co_speaker_inline_soft_deletes_and_restores_removed_email(rf, admin_superuser):
    co_speaker = SubmissionCoSpeakerFactory(
        user=None, email="co-speaker@example.org", invited=True, accepted=True
    )
    invited_at = co_speaker.invited_at
    submission = co_speaker.submission
    request = rf.post("/")
    request.user = admin_superuser
    formset_class = SubmissionCoSpeakerInline(Submission, AdminSite()).get_formset(
        request, submission
    )
    prefix = formset_class.get_default_prefix()

    delete_formset = formset_class(
        data={
            f"{prefix}-TOTAL_FORMS": "1",
            f"{prefix}-INITIAL_FORMS": "1",
            f"{prefix}-0-id": co_speaker.id,
            f"{prefix}-0-submission": submission.id,
            f"{prefix}-0-email": co_speaker.email,
            f"{prefix}-0-DELETE": "on",
        },
        instance=submission,
    )
    assert delete_formset.is_valid()
    delete_formset.save()

    co_speaker.refresh_from_db()
    assert co_speaker.removed_at is not None
    assert co_speaker.accepted_at is None
    assert co_speaker.invited_at == invited_at
    assert not submission.co_speakers.exists()

    readd_formset = formset_class(
        data={
            f"{prefix}-TOTAL_FORMS": "1",
            f"{prefix}-INITIAL_FORMS": "0",
            f"{prefix}-0-submission": submission.id,
            f"{prefix}-0-email": "Co-Speaker@Example.org",
        },
        instance=submission,
    )
    assert readd_formset.is_valid()
    readd_formset.save()

    co_speaker.refresh_from_db()
    assert co_speaker.removed_at is None
    assert co_speaker.invited_at == invited_at
    assert list(submission.co_speakers.values_list("id", flat=True)) == [co_speaker.id]

    other = SubmissionCoSpeakerFactory(
        submission=submission,
        user=None,
        email="other@example.org",
        invited=True,
        removed=True,
    )
    other_invited_at = other.invited_at
    rename_formset = formset_class(
        data={
            f"{prefix}-TOTAL_FORMS": "1",
            f"{prefix}-INITIAL_FORMS": "1",
            f"{prefix}-0-id": co_speaker.id,
            f"{prefix}-0-submission": submission.id,
            f"{prefix}-0-email": "Other@Example.org",
        },
        instance=submission,
    )
    assert rename_formset.is_valid()
    rename_formset.save()

    co_speaker.refresh_from_db()
    assert co_speaker.email == "Other@Example.org"
    assert co_speaker.invited_at == other_invited_at
    assert not SubmissionCoSpeaker.all_objects.filter(pk=other.pk).exists()
