from notifications.models import EmailTemplateIdentifier
from notifications.tests.factories import EmailTemplateFactory
from i18n.strings import LazyI18nString

from unittest.mock import patch
from conferences.tests.factories import ConferenceFactory
import pytest
from submissions.models import Submission
from submissions.tasks import (
    notify_new_cfp_submission,
    send_co_speaker_added_email,
    send_proposal_in_waiting_list_email,
    send_proposal_rejected_email,
)
from submissions.tests.factories import SubmissionCoSpeakerFactory, SubmissionFactory
from users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "topic_name,tags,expected_fields",
    [
        (None, [], None),
        (
            "Web",
            [],
            [
                {"type": "mrkdwn", "text": "*Topic*"},
                {"type": "plain_text", "text": "Web"},
            ],
        ),
        (
            "Web",
            ["python"],
            [
                {"type": "mrkdwn", "text": "*Topic*"},
                {"type": "plain_text", "text": "Web"},
                {"type": "mrkdwn", "text": "*Tags*"},
                {"type": "plain_text", "text": "python"},
            ],
        ),
    ],
)
def test_handle_new_cfp_submission(topic_name, tags, expected_fields):
    user = UserFactory(
        full_name="Marco Acierno",
        email="marco@placeholder.it",
        name="Marco",
        username="marco",
    )

    conference = ConferenceFactory(
        slack_new_proposal_channel_id="C123456",
        topics=(topic_name,) if topic_name else (),
    )

    submission = SubmissionFactory(
        conference=conference,
        speaker=user,
        topic=None,
        custom_topic=topic_name,
        tags=tags,
    )

    with patch("submissions.tasks.slack") as slack_mock:
        notify_new_cfp_submission(
            submission_id=submission.id,
            conference_id=conference.id,
            admin_url="https://admin/",
        )

    slack_mock.send_message.assert_called_once()
    assert "Marco Acierno" in str(slack_mock.send_message.mock_calls[0])
    attachments = slack_mock.send_message.call_args.args[1]
    section = attachments[0]["blocks"][0]
    assert section.get("fields") == expected_fields


def test_send_proposal_rejected_email(sent_emails):
    submission = SubmissionFactory(
        conference__name=LazyI18nString({"en": "Conf"}),
        title=LazyI18nString({"en": "Title"}),
        speaker__full_name="Marco",
        status=Submission.STATUS.rejected,
    )

    EmailTemplateFactory(
        conference=submission.conference,
        identifier=EmailTemplateIdentifier.proposal_rejected,
    )

    send_proposal_rejected_email(
        proposal_id=submission.id,
    )

    # Verify that the correct email template was used and email was sent
    emails_sent = sent_emails()
    assert emails_sent.count() == 1

    sent_email = emails_sent.first()
    assert (
        sent_email.email_template.identifier
        == EmailTemplateIdentifier.proposal_rejected
    )
    assert sent_email.email_template.conference == submission.conference
    assert sent_email.recipient == submission.speaker
    assert sent_email.recipient_email == submission.speaker.email

    # Verify placeholders were processed correctly
    assert sent_email.placeholders["proposal_title"] == "Title"
    assert sent_email.placeholders["proposal_type"] == submission.type.name
    assert sent_email.placeholders["conference_name"] == "Conf"
    assert sent_email.placeholders["speaker_name"] == "Marco"


def test_send_proposal_in_waiting_list_email(sent_emails):
    submission = SubmissionFactory(
        conference__name=LazyI18nString({"en": "Conf"}),
        title=LazyI18nString({"en": "Title"}),
        speaker__full_name="Marco",
        status=Submission.STATUS.waiting_list,
    )

    EmailTemplateFactory(
        conference=submission.conference,
        identifier=EmailTemplateIdentifier.proposal_in_waiting_list,
    )

    send_proposal_in_waiting_list_email(
        proposal_id=submission.id,
    )

    # Verify that the correct email template was used and email was sent
    emails_sent = sent_emails()
    assert emails_sent.count() == 1

    sent_email = emails_sent.first()
    assert (
        sent_email.email_template.identifier
        == EmailTemplateIdentifier.proposal_in_waiting_list
    )
    assert sent_email.email_template.conference == submission.conference
    assert sent_email.recipient == submission.speaker
    assert sent_email.recipient_email == submission.speaker.email

    # Verify placeholders were processed correctly
    assert sent_email.placeholders["proposal_title"] == "Title"
    assert sent_email.placeholders["proposal_type"] == submission.type.name
    assert sent_email.placeholders["conference_name"] == "Conf"
    assert sent_email.placeholders["speaker_name"] == "Marco"


@pytest.mark.parametrize("has_account", [True, False])
def test_send_co_speaker_added_email(sent_emails, settings, has_account):
    settings.FRONTEND_URL = "https://pycon.it"
    submission = SubmissionFactory(
        conference__name=LazyI18nString({"en": "Conf"}),
        title=LazyI18nString({"en": "<a href='https://x'>Title</a>"}),
        speaker__full_name="Marco & <b>co</b>",
        languages=["en"],
    )
    co_speaker = SubmissionCoSpeakerFactory(
        submission=submission,
        user=UserFactory(full_name="Ester") if has_account else None,
        email="ester@example.org",
    )
    EmailTemplateFactory(
        conference=submission.conference,
        identifier=EmailTemplateIdentifier.proposal_co_speaker_added,
    )

    send_co_speaker_added_email(co_speaker_id=co_speaker.id)

    co_speaker.refresh_from_db()
    assert co_speaker.invited_at is not None
    sent_email = sent_emails().get()
    assert sent_email.recipient == co_speaker.user
    assert sent_email.recipient_email == (
        co_speaker.user.email if has_account else "ester@example.org"
    )
    assert sent_email.placeholders == {
        "conference_name": "Conf",
        "user_name": "Ester" if has_account else "there",
        "speaker_name": "Marco &amp; &lt;b&gt;co&lt;/b&gt;",
        "proposal_title": "&lt;a href=&#x27;https://x&#x27;&gt;Title&lt;/a&gt;",
        "proposal_url": f"https://pycon.it/submission/{submission.hashid}",
        "accept_url": (
            f"https://pycon.it/submission/{submission.hashid}/co-speaker-invitation"
        ),
        "has_account": has_account,
        "signup_url": (
            "https://pycon.it/signup?next=%2Fsubmission%2F"
            f"{submission.hashid}%2Fco-speaker-invitation"
        ),
    }


@pytest.mark.parametrize("same_submission,expected_emails", [(True, 1), (False, 2)])
def test_send_co_speaker_added_email_once_per_submission_and_email(
    sent_emails, same_submission, expected_emails
):
    submission = SubmissionFactory(languages=["en"])
    EmailTemplateFactory(
        conference=submission.conference,
        identifier=EmailTemplateIdentifier.proposal_co_speaker_added,
    )
    co_speaker = SubmissionCoSpeakerFactory(
        submission=submission, user=None, email="ester@example.org"
    )
    send_co_speaker_added_email(co_speaker_id=co_speaker.id)
    sent_emails().get().mark_as_sent("message-1")
    co_speaker.soft_delete()

    if same_submission:
        co_speaker.restore()
        readded_co_speaker = co_speaker
    else:
        readded_co_speaker = SubmissionCoSpeakerFactory(
            submission=SubmissionFactory(
                conference=submission.conference, languages=["en"]
            ),
            user=None,
            email="Ester@example.org",
        )

    send_co_speaker_added_email(co_speaker_id=readded_co_speaker.id)

    assert sent_emails().count() == expected_emails


def test_send_co_speaker_added_email_skips_removed_co_speaker(sent_emails):
    submission = SubmissionFactory(languages=["en"])
    EmailTemplateFactory(
        conference=submission.conference,
        identifier=EmailTemplateIdentifier.proposal_co_speaker_added,
    )
    co_speaker = SubmissionCoSpeakerFactory(
        submission=submission, user=None, email="ester@example.org", removed=True
    )

    send_co_speaker_added_email(co_speaker_id=co_speaker.id)

    co_speaker.refresh_from_db()
    assert co_speaker.invited_at is None
    assert not sent_emails().exists()
