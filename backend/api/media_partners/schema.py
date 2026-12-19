from typing import Annotated, Union

import strawberry
from django.db.models import Prefetch
from django.db.models.functions import Lower
from strawberry.tools import create_type

from api.context import Info
from api.media_partners.permissions import CanAddMediaPartners, CanEditMediaPartners
from api.media_partners.types import (
    AddMediaPartnershipError,
    CommunityKindOption,
    MediaPartnershipBoard,
    MediaPartnershipStatus,
    MediaPartnershipStatusColumn,
    MoveMediaPartnershipError,
    SendMediaPartnerInvitationError,
)
from conferences import models as conference_models
from media_partners import models
from media_partners.board import CannotAddPartnership, add_partnership, move_partnership
from media_partners.invitations import InvitationError, send_invitation
from media_partners.querysets import newest_first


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
    if can_add:
        communities = (
            models.Community.objects.filter(is_active=True)
            .exclude(partnerships__conference_id=conference_id)
            .select_related("language")
            .prefetch_related(
                Prefetch(
                    "partnerships",
                    queryset=models.MediaPartnership.objects.select_related(
                        "conference"
                    ).order_by(*newest_first("conference__")),
                    to_attr="board_editions",
                )
            )
            .order_by(Lower("name"))
        )
    partner_conferences = conference_models.Conference.objects.none()
    if can_add:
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


MoveMediaPartnershipResult = Annotated[
    Union[MediaPartnershipBoard, MoveMediaPartnershipError],
    strawberry.union(name="MoveMediaPartnershipResult"),
]


@strawberry.mutation(permission_classes=[CanEditMediaPartners])
def move_media_partnership(
    info: Info, input: MoveMediaPartnershipInput
) -> MoveMediaPartnershipResult:
    not_found = MoveMediaPartnershipError(
        message="This media partnership is not in this conference."
    )
    partnership_id = str(input.id)
    if not (partnership_id.isascii() and partnership_id.isdigit()):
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

    return _board(info, input.conference_id)


@strawberry.input
class AddMediaPartnershipInput:
    conference_id: strawberry.ID
    community_id: strawberry.ID
    position: int


AddMediaPartnershipResult = Annotated[
    Union[MediaPartnershipBoard, AddMediaPartnershipError],
    strawberry.union(name="AddMediaPartnershipResult"),
]


@strawberry.mutation(permission_classes=[CanAddMediaPartners])
def add_media_partnership(
    info: Info, input: AddMediaPartnershipInput
) -> AddMediaPartnershipResult:
    community_id = str(input.community_id)
    community = (
        models.Community.objects.filter(id=community_id).first()
        if community_id.isascii() and community_id.isdigit()
        else None
    )
    if community is None:
        return AddMediaPartnershipError(message="This community does not exist.")

    try:
        add_partnership(
            conference=conference_models.Conference.objects.get(id=input.conference_id),
            community=community,
            position=input.position,
            added_by=info.context.request.user,
        )
    except CannotAddPartnership as e:
        return AddMediaPartnershipError(message=str(e))

    return _board(info, input.conference_id)


@strawberry.input
class SendMediaPartnerInvitationInput:
    conference_id: strawberry.ID
    id: strawberry.ID


SendMediaPartnerInvitationResult = Annotated[
    Union[MediaPartnershipBoard, SendMediaPartnerInvitationError],
    strawberry.union(name="SendMediaPartnerInvitationResult"),
]


@strawberry.mutation(permission_classes=[CanEditMediaPartners])
def send_media_partner_invitation(
    info: Info, input: SendMediaPartnerInvitationInput
) -> SendMediaPartnerInvitationResult:
    partnership_id = str(input.id)
    partnership = (
        models.MediaPartnership.objects.for_conference(input.conference_id)
        .select_related("community__language", "conference")
        .filter(id=partnership_id)
        .first()
        if partnership_id.isascii() and partnership_id.isdigit()
        else None
    )
    if partnership is None:
        return SendMediaPartnerInvitationError(
            message="This media partnership is not in this conference."
        )

    try:
        send_invitation(partnership, sent_by=info.context.request.user)
    except (InvitationError, models.InvalidStatusTransition) as e:
        return SendMediaPartnerInvitationError(message=str(e))

    return _board(info, input.conference_id)


MediaPartnersQuery = create_type("MediaPartnersQuery", [media_partnership_board])
MediaPartnersMutation = create_type(
    "MediaPartnersMutation",
    [move_media_partnership, add_media_partnership, send_media_partner_invitation],
)
