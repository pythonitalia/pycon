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

    @strawberry_django.field(only=["community__name"])
    def community_name(self) -> str:
        return self.community.name

    @strawberry_django.field(only=["community__language__code"])
    def language_code(self) -> str:
        language = self.community.language
        return language.code if language else ""

    @strawberry_django.field(only=["assignee__full_name", "assignee__email"])
    def assignee_name(self) -> str:
        if self.assignee is None:
            return ""

        return self.assignee.full_name or self.assignee.email

    @strawberry.field
    def allowed_statuses(self) -> list[MediaPartnershipStatus]:
        return sorted(self.ALLOWED_TRANSITIONS[self.status])


@strawberry.type
class MediaPartnershipBoard:
    statuses: list[MediaPartnershipStatusColumn]
    partnerships: list[MediaPartnership]


@strawberry.type
class MoveMediaPartnershipError:
    message: str
