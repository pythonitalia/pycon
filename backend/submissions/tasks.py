from urllib.parse import urlencode, urljoin

from django.conf import settings
from django.utils.html import escape

from notifications.models import EmailTemplate, EmailTemplateIdentifier, SentEmail
from integrations import slack
from grants.tasks import get_name
from users.models import User
import logging

from pycon.celery import app

logger = logging.getLogger(__name__)


@app.task
def notify_new_cfp_submission(*, submission_id, conference_id, admin_url):
    from conferences.models import Conference
    from submissions.models import Submission

    conference = Conference.objects.get(id=conference_id)
    submission = Submission.objects.get(id=submission_id)

    title = submission.title.localize("en")
    elevator_pitch = submission.elevator_pitch.localize("en")
    submission_type = submission.type.name

    speaker_id = submission.speaker_id
    tags = ",".join(submission.tags.values_list("name", flat=True))

    speaker = User.objects.get(id=speaker_id)
    user_name = get_name(speaker)

    fields = []
    if submission.topic:
        fields += [
            {"type": "mrkdwn", "text": "*Topic*"},
            {"type": "plain_text", "text": submission.topic.name},
        ]
    # Slack rejects the whole message if a plain_text field is empty.
    if tags:
        fields += [
            {"type": "mrkdwn", "text": "*Tags*"},
            {"type": "plain_text", "text": tags},
        ]

    section = {
        "type": "section",
        "text": {
            "type": "mrkdwn",
            "text": f"*<{admin_url}|{title.capitalize()}>*\n"
            f"*Elevator Pitch*\n{elevator_pitch}",
        },
    }
    if fields:
        section["fields"] = fields

    slack.send_message(
        [
            {
                "type": "section",
                "text": {
                    "text": f"New _{submission_type}_ proposal by {user_name}",
                    "type": "mrkdwn",
                },
            }
        ],
        [{"blocks": [section]}],
        oauth_token=conference.get_slack_oauth_token(),
        channel_id=conference.slack_new_proposal_channel_id,
    )


@app.task
def send_proposal_rejected_email(proposal_id):
    from submissions.models import Submission

    proposal = Submission.objects.get(id=proposal_id)
    proposal_speaker = proposal.speaker

    conference = proposal.conference
    language_code = proposal.languages.first().code
    conference_name = proposal.conference.name.localize(language_code)

    email_template = EmailTemplate.objects.for_conference(conference).get_by_identifier(
        EmailTemplateIdentifier.proposal_rejected
    )
    email_template.send_email(
        recipient=proposal_speaker,
        placeholders={
            "proposal_title": proposal.title.localize(language_code),
            "proposal_type": proposal.type.name,
            "conference_name": conference_name,
            "speaker_name": get_name(proposal_speaker, "there"),
        },
    )

    logger.info("Sending email to speaker for rejected proposal %s", proposal.id)


@app.task
def send_proposal_in_waiting_list_email(proposal_id):
    from submissions.models import Submission

    proposal = Submission.objects.get(id=proposal_id)
    proposal_speaker = proposal.speaker

    conference = proposal.conference
    language_code = proposal.languages.first().code
    conference_name = proposal.conference.name.localize(language_code)

    email_template = EmailTemplate.objects.for_conference(conference).get_by_identifier(
        EmailTemplateIdentifier.proposal_in_waiting_list
    )

    email_template.send_email(
        recipient=proposal_speaker,
        placeholders={
            "proposal_title": proposal.title.localize(language_code),
            "proposal_type": proposal.type.name,
            "conference_name": conference_name,
            "speaker_name": get_name(proposal_speaker, "there"),
        },
    )

    logger.info("Sending email to speaker in waiting list for proposal %s", proposal.id)


@app.task
def send_co_speaker_added_email(*, co_speaker_id):
    from submissions.models import SubmissionCoSpeaker

    co_speaker = (
        SubmissionCoSpeaker.objects.select_related(
            "submission__conference", "submission__speaker", "user"
        )
        .filter(id=co_speaker_id)
        .first()
    )

    if not co_speaker:
        return

    proposal = co_speaker.submission
    conference = proposal.conference
    language_code = proposal.languages.first().code

    recipient_email = co_speaker.user.email if co_speaker.user else co_speaker.email
    proposal_url = urljoin(settings.FRONTEND_URL, f"/submission/{proposal.hashid}")
    accept_path = f"/submission/{proposal.hashid}/co-speaker-invitation"

    # Removing and re-adding a co-speaker must not email them again.
    if SentEmail.objects.filter(
        email_template__identifier=EmailTemplateIdentifier.proposal_co_speaker_added,
        recipient_email__iexact=recipient_email,
        placeholders__proposal_url=proposal_url,
    ).exists():
        return

    email_template = EmailTemplate.objects.for_conference(conference).get_by_identifier(
        EmailTemplateIdentifier.proposal_co_speaker_added
    )
    email_template.send_email(
        recipient=co_speaker.user,
        recipient_email=recipient_email,
        placeholders={
            "conference_name": conference.name.localize(language_code),
            "user_name": get_name(co_speaker.user, "there"),
            # The email renderer does not autoescape, and the speaker writes these.
            "speaker_name": escape(get_name(proposal.speaker)),
            "proposal_title": escape(proposal.title.localize(language_code)),
            "proposal_url": proposal_url,
            "accept_url": urljoin(settings.FRONTEND_URL, accept_path),
            "has_account": co_speaker.user is not None,
            "signup_url": urljoin(
                settings.FRONTEND_URL, f"/signup?{urlencode({'next': accept_path})}"
            ),
        },
    )
