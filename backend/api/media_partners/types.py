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
