from typing import Annotated, Union

import strawberry
from strawberry.tools import create_type

from api.context import Info
from api.media_partners.permissions import CanEditMediaPartners
from api.media_partners.types import (
    MediaPartnership,
    MediaPartnershipBoard,
    MediaPartnershipStatus,
    MediaPartnershipStatusColumn,
    MoveMediaPartnershipError,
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
            MediaPartnershipStatusColumn(value=status, label=status.label)
            for status in models.MediaPartnership.Status
        ],
        partnerships=list(partnerships),
    )


@strawberry.input
class MoveMediaPartnershipInput:
    conference_id: strawberry.ID
    id: strawberry.ID
    status: MediaPartnershipStatus
    position: int


MoveMediaPartnershipResult = Annotated[
    Union[MediaPartnership, MoveMediaPartnershipError],
    strawberry.union(name="MoveMediaPartnershipResult"),
]


@strawberry.mutation(permission_classes=[CanEditMediaPartners])
def move_media_partnership(
    info: Info, input: MoveMediaPartnershipInput
) -> MoveMediaPartnershipResult:
    not_found = MoveMediaPartnershipError(
        message="This media partnership is not in this conference."
    )
    if not str(input.id).isdigit():
        return not_found

    partnership = (
        models.MediaPartnership.objects.for_conference(input.conference_id)
        .filter(id=input.id)
        .first()
    )
    if partnership is None:
        return not_found

    try:
        move_partnership(
            partnership,
            status=models.MediaPartnership.Status(input.status),
            position=input.position,
            moved_by=info.context.request.user,
        )
    except models.MediaPartnership.DoesNotExist:
        return not_found
    except models.InvalidStatusTransition as e:
        return MoveMediaPartnershipError(message=str(e))

    return partnership


MediaPartnersQuery = create_type("MediaPartnersQuery", [media_partnership_board])
MediaPartnersMutation = create_type("MediaPartnersMutation", [move_media_partnership])
