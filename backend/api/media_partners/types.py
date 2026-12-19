import strawberry
import strawberry_django

from api.context import Info
from media_partners import models


@strawberry_django.type(models.MediaPartnership)
class MediaPartner:
    id: strawberry.auto

    @strawberry_django.field(only=["community__name"])
    def name(self) -> str:
        return self.community.name

    @strawberry_django.field(only=["website", "community__website"])
    def link(self) -> str:
        return self.display_website

    @strawberry_django.field(only=["logo", "community__logo"])
    def image(self, info: Info) -> str:
        logo = self.display_logo_optimized
        if logo is None:
            return ""

        return info.context.request.build_absolute_uri(logo.url)


MediaPartnershipStatus = strawberry.enum(models.MediaPartnershipStatus)


CommunityKind = strawberry.enum(models.Community.Kind, name="CommunityKind")


@strawberry.type
class CommunityKindOption:
    value: CommunityKind
    label: str


@strawberry.type
class MediaPartnershipStatusColumn:
    value: MediaPartnershipStatus
    label: str


@strawberry_django.type(models.MediaPartnership)
class MediaPartnership:
    id: strawberry.auto
    status: MediaPartnershipStatus
    position: strawberry.auto
    notes: strawberry.auto

    @strawberry.field
    def community_name(self) -> str:
        return self.community.name

    @strawberry.field
    def language_code(self) -> str:
        language = self.community.language
        return language.code if language else ""

    @strawberry.field
    def kind(self) -> CommunityKind:
        return models.Community.Kind(self.community.kind)

    @strawberry.field
    def assignee_id(self) -> strawberry.ID | None:
        return self.assignee_id

    @strawberry.field
    def assignee_name(self) -> str:
        if self.assignee is None:
            return ""

        return self.assignee.full_name or self.assignee.email

    @strawberry.field
    def contact_emails(self) -> list[str]:
        return [
            contact.email for contact in self.community.contacts.all() if contact.email
        ]

    @strawberry.field
    def allowed_statuses(self) -> list[MediaPartnershipStatus]:
        # The own status is allowed too: a drop in the same column reorders.
        return sorted(
            {self.Status(self.status), *self.ALLOWED_TRANSITIONS[self.status]}
        )


@strawberry.type
class MediaPartnershipBoardEdition:
    conference_code: str
    status: MediaPartnershipStatus
    is_published: bool


@strawberry_django.type(models.Community)
class MediaPartnershipBoardCommunity:
    id: strawberry.auto
    name: strawberry.auto

    @strawberry.field
    def kind(self) -> CommunityKind:
        return models.Community.Kind(self.kind)

    @strawberry.field(description="Its media partnerships, newest conference first.")
    def editions(self) -> list[MediaPartnershipBoardEdition]:
        return [
            MediaPartnershipBoardEdition(
                conference_code=partnership.conference.code,
                status=models.MediaPartnership.Status(partnership.status),
                is_published=(
                    partnership.status in models.MediaPartnership.PUBLISHED_STATUSES
                ),
            )
            for partnership in self.newest_editions
        ]

    @strawberry.field
    def language_code(self) -> str:
        return self.language.code if self.language else ""

    @strawberry.field
    def last_conference_code(self) -> str:
        if not self.newest_editions:
            return ""

        return self.newest_editions[0].conference.code

    @strawberry.field
    def last_status(self) -> MediaPartnershipStatus | None:
        if not self.newest_editions:
            return None

        return models.MediaPartnership.Status(self.newest_editions[0].status)


@strawberry.type
class MediaPartnershipBoard:
    statuses: list[MediaPartnershipStatusColumn]
    kinds: list[CommunityKindOption]
    partnerships: list[MediaPartnership]
    communities: list[MediaPartnershipBoardCommunity] = strawberry.field(
        description=(
            "Active communities that are not yet in this conference. "
            "Empty when the viewer cannot add partnerships."
        )
    )
    partner_conferences: list[str] = strawberry.field(
        description=(
            "Codes of the other conferences that had media partners, newest first."
        )
    )
    can_add_partnerships: bool


@strawberry.type
class MoveMediaPartnershipError:
    message: str


@strawberry.type
class AddMediaPartnershipError:
    message: str


@strawberry.type
class SendMediaPartnerInvitationError:
    message: str
