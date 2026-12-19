import strawberry
from strawberry.tools import create_type

from api.context import Info
from api.media_partners.permissions import CanEditMediaPartners
from api.media_partners.types import (
    MediaPartnership,
    MediaPartnershipBoard,
    MediaPartnershipStatusColumn,
)
from media_partners import models
from media_partners.board import move_partnership


@strawberry.field(permission_classes=[CanEditMediaPartners])
def media_partnership_board(conference_id: strawberry.ID) -> MediaPartnershipBoard:
    partnerships = (
        models.MediaPartnership.objects.for_conference(conference_id)
        .select_related("community__language", "assignee")
        .order_by("position", "id")
    )
    return MediaPartnershipBoard(
        statuses=[
            MediaPartnershipStatusColumn(value=value, label=label)
            for value, label in models.MediaPartnership.Status.choices
        ],
        partnerships=list(partnerships),
    )


@strawberry.input
class MoveMediaPartnershipInput:
    conference_id: strawberry.ID
    id: strawberry.ID
    status: str
    position: int


@strawberry.mutation(permission_classes=[CanEditMediaPartners])
def move_media_partnership(
    info: Info, input: MoveMediaPartnershipInput
) -> MediaPartnership:
    partnership = models.MediaPartnership.objects.for_conference(
        input.conference_id
    ).get(id=input.id)
    status = models.MediaPartnership.Status(input.status)
    move_partnership(
        partnership,
        status=status,
        position=input.position,
        moved_by=info.context.request.user,
    )
    return partnership


MediaPartnersQuery = create_type("MediaPartnersQuery", [media_partnership_board])
MediaPartnersMutation = create_type("MediaPartnersMutation", [move_media_partnership])
