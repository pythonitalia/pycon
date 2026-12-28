from django.db import transaction

from media_partners.board import transition_partnership
from media_partners.models import MediaPartnership
from notifications.models import EmailTemplate, EmailTemplateIdentifier


class InvitationError(Exception):
    pass


def send_invitation(partnership: MediaPartnership, *, sent_by) -> None:
    community = partnership.community
    if not community.is_active:
        raise InvitationError(f"{community} is marked as not to contact.")

    emails = [contact for contact in community.contacts.all() if contact.email]
    if not emails:
        raise InvitationError(f"{community} has no contact with an email.")

    template = (
        EmailTemplate.objects.for_conference(partnership.conference)
        .filter(identifier=EmailTemplateIdentifier.media_partner_invitation)
        .first()
    )
    if template is None:
        raise InvitationError(
            f"Create the media partner invitation email template for "
            f"{partnership.conference} first."
        )

    language = community.language.code if community.language else "en"
    with transaction.atomic():
        transition_partnership(
            partnership, status=MediaPartnership.Status.CONTACTED, changed_by=sent_by
        )
        for contact in emails:
            template.send_email(
                recipient_email=contact.email,
                placeholders={
                    "conference_name": partnership.conference.name.localize(language),
                    "community_name": community.name,
                    "contact_name": contact.name,
                    "language": language,
                },
            )
