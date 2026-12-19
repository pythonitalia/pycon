import pytest
from django.contrib.admin.models import LogEntry

from conferences.tests.factories import ConferenceFactory
from i18n.strings import LazyI18nString
from languages.tests.factories import LanguageFactory
from media_partners.invitations import InvitationError, send_invitation
from media_partners.models import InvalidStatusTransition, MediaPartnership
from media_partners.tests.factories import (
    CommunityContactFactory,
    CommunityFactory,
    MediaPartnershipFactory,
)
from notifications.models import EmailTemplateIdentifier
from notifications.tests.factories import EmailTemplateFactory

pytestmark = pytest.mark.django_db

Status = MediaPartnership.Status


def invitation_template(conference):
    return EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.media_partner_invitation,
        subject="{{ conference_name }} x {{ community_name }}",
    )


def test_invitation_goes_to_every_contact_email_and_marks_contacted(
    admin_user, sent_emails
):
    conference = ConferenceFactory(
        name=LazyI18nString({"en": "PyCon Italia", "it": "PyCon Italia IT"})
    )
    community = CommunityFactory(name="PyBari", language=LanguageFactory(code="it"))
    CommunityContactFactory(community=community, name="Ada", email="ada@example.org")
    CommunityContactFactory(community=community, name="Grace", email="")
    partnership = MediaPartnershipFactory(
        conference=conference, community=community, position=3
    )
    contacted = MediaPartnershipFactory(
        conference=conference, status=Status.CONTACTED, position=0
    )
    invitation_template(conference)

    send_invitation(partnership, sent_by=admin_user)

    email = sent_emails().get()
    assert email.recipient_email == "ada@example.org"
    assert email.subject == "PyCon Italia IT x PyBari"
    assert email.placeholders["contact_name"] == "Ada"
    assert email.placeholders["language"] == "it"
    assert partnership.status == Status.CONTACTED
    assert list(
        MediaPartnership.objects.filter(status=Status.CONTACTED).order_by("position")
    ) == [partnership, contacted]
    assert LogEntry.objects.get().user == admin_user


@pytest.mark.parametrize(
    ("is_active", "email", "status", "has_template", "error"),
    [
        (False, "ada@example.org", Status.TO_CONTACT, True, InvitationError),
        (True, "", Status.TO_CONTACT, True, InvitationError),
        (True, "ada@example.org", Status.TO_CONTACT, False, InvitationError),
        (True, "ada@example.org", Status.ACCEPTED, True, InvalidStatusTransition),
    ],
)
def test_invitation_sends_nothing_when_it_cannot_be_sent(
    admin_user, sent_emails, is_active, email, status, has_template, error
):
    community = CommunityFactory(is_active=is_active)
    CommunityContactFactory(community=community, email=email)
    partnership = MediaPartnershipFactory(community=community, status=status)
    if has_template:
        invitation_template(partnership.conference)

    with pytest.raises(error):
        send_invitation(partnership, sent_by=admin_user)

    partnership.refresh_from_db()
    assert partnership.status == status
    assert not sent_emails().exists()
