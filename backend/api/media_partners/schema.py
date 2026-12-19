from typing import Annotated, Union

import strawberry
from django.db.models.functions import Lower
from strawberry.tools import create_type

from api.context import Info
from api.media_partners.ids import as_pk
from api.media_partners.permissions import CanAddMediaPartners, CanEditMediaPartners
from api.media_partners.types import (
    CommunityKindOption,
    MediaPartnershipBoard,
    MediaPartnershipBoardError,
    MediaPartnershipStatus,
    MediaPartnershipStatusColumn,
)
from conferences import models as conference_models
from media_partners import models
from media_partners.board import CannotAddPartnership, add_partnership, move_partnership
from media_partners.invitations import InvitationError, send_invitation
from media_partners.querysets import newest_first

NOT_IN_CONFERENCE = "This media partnership is not in this conference."


def _board(info: Info, conference_id: strawberry.ID) -> MediaPartnershipBoard:
    conference = conference_models.Conference.objects.get(id=conference_id)
    can_add = info.context.request.user.has_perm(
        "media_partners.add_mediapartnership", conference
    )
    partnerships = (
        models.MediaPartnership.objects.for_conference(conference_id)
        .select_related("community__language", "assignee")
        .prefetch_related("community__contacts")
        .order_by("position", "id")
    )
    communities = models.Community.objects.none()
    partner_conferences = conference_models.Conference.objects.none()
    if can_add:
        communities = (
            models.Community.objects.addable_to(conference_id)
            .select_related("language")
            .with_editions()
            .order_by(Lower("name"))
        )
        partner_conferences = (
            conference_models.Conference.objects.filter(
                media_partnerships__isnull=False
            )
            .exclude(id=conference_id)
            .distinct()
            .order_by(*newest_first())
        )

    return MediaPartnershipBoard(
        statuses=[
            MediaPartnershipStatusColumn(
                value=models.MediaPartnership.Status(value), label=label
            )
            for value, label in models.MediaPartnership.Status.choices
        ],
        kinds=[
            CommunityKindOption(value=models.Community.Kind(value), label=label)
            for value, label in models.Community.Kind.choices
        ],
        partnerships=list(partnerships),
        communities=list(communities),
        partner_conferences=list(partner_conferences.values_list("code", flat=True)),
        can_add_partnerships=can_add,
    )


def _partnership(
    conference_id: strawberry.ID, id: strawberry.ID
) -> models.MediaPartnership | None:
    pk = as_pk(id)
    if pk is None:
        return None

    return (
        models.MediaPartnership.objects.for_conference(conference_id)
        .select_related("community__language", "conference")
        .filter(id=pk)
        .first()
    )


MediaPartnershipBoardResult = Annotated[
    Union[MediaPartnershipBoard, MediaPartnershipBoardError],
    strawberry.union(name="MediaPartnershipBoardResult"),
]


@strawberry.field(permission_classes=[CanEditMediaPartners])
def media_partnership_board(
    info: Info, conference_id: strawberry.ID
) -> MediaPartnershipBoard:
    return _board(info, conference_id)


@strawberry.input
class MoveMediaPartnershipInput:
    conference_id: strawberry.ID
    id: strawberry.ID
    status: MediaPartnershipStatus
    position: int


@strawberry.mutation(permission_classes=[CanEditMediaPartners])
def move_media_partnership(
    info: Info, input: MoveMediaPartnershipInput
) -> MediaPartnershipBoardResult:
    partnership = _partnership(input.conference_id, input.id)
    if partnership is None:
        return MediaPartnershipBoardError(message=NOT_IN_CONFERENCE)

    try:
        move_partnership(
            partnership,
            status=models.MediaPartnership.Status(input.status),
            position=input.position,
            moved_by=info.context.request.user,
        )
    except models.MediaPartnership.DoesNotExist:
        return MediaPartnershipBoardError(message=NOT_IN_CONFERENCE)
    except models.InvalidStatusTransition as e:
        return MediaPartnershipBoardError(message=str(e))

    return _board(info, input.conference_id)


@strawberry.input
class AddMediaPartnershipInput:
    conference_id: strawberry.ID
    community_id: strawberry.ID
    position: int


@strawberry.mutation(permission_classes=[CanAddMediaPartners])
def add_media_partnership(
    info: Info, input: AddMediaPartnershipInput
) -> MediaPartnershipBoardResult:
    pk = as_pk(input.community_id)
    community = models.Community.objects.filter(id=pk).first() if pk else None
    if community is None:
        return MediaPartnershipBoardError(message="This community does not exist.")

    try:
        add_partnership(
            conference=conference_models.Conference.objects.get(id=input.conference_id),
            community=community,
            position=input.position,
            added_by=info.context.request.user,
        )
    except CannotAddPartnership as e:
        return MediaPartnershipBoardError(message=str(e))

    return _board(info, input.conference_id)


@strawberry.input
class SendMediaPartnerInvitationInput:
    conference_id: strawberry.ID
    id: strawberry.ID


@strawberry.mutation(permission_classes=[CanEditMediaPartners])
def send_media_partner_invitation(
    info: Info, input: SendMediaPartnerInvitationInput
) -> MediaPartnershipBoardResult:
    partnership = _partnership(input.conference_id, input.id)
    if partnership is None:
        return MediaPartnershipBoardError(message=NOT_IN_CONFERENCE)

    try:
        send_invitation(partnership, sent_by=info.context.request.user)
    except (InvitationError, models.InvalidStatusTransition) as e:
        return MediaPartnershipBoardError(message=str(e))

    return _board(info, input.conference_id)


MediaPartnersQuery = create_type("MediaPartnersQuery", [media_partnership_board])
MediaPartnersMutation = create_type(
    "MediaPartnersMutation",
    [move_media_partnership, add_media_partnership, send_media_partner_invitation],
)
