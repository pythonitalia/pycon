from django.db import transaction
from django.utils import timezone

from conferences.models import Conference
from custom_admin.audit import create_addition_admin_log_entry
from media_partners.models import Community, MediaPartnership, MediaPartnershipStatus
from users.models import User


class CannotAddPartnership(Exception):
    pass


class CommunityNotActive(CannotAddPartnership):
    pass


class AlreadyInConference(CannotAddPartnership):
    pass


def move_partnership(
    partnership: MediaPartnership,
    *,
    status: MediaPartnershipStatus,
    position: int,
    moved_by: User,
) -> None:
    with transaction.atomic():
        _lock_board(partnership.conference_id)
        partnership.refresh_from_db(fields=["status", "position"])
        if status != partnership.status:
            partnership.transition_to(status, changed_by=moved_by)

        _place(partnership, status=status, position=position)


def transition_partnership(
    partnership: MediaPartnership,
    *,
    status: MediaPartnershipStatus,
    changed_by: User,
) -> None:
    with transaction.atomic():
        _lock_board(partnership.conference_id)
        partnership.refresh_from_db(fields=["position"])
        partnership.transition_to(status, changed_by=changed_by)
        _place(partnership, status=status, position=0)


def add_partnership(
    *,
    conference: Conference,
    community: Community,
    added_by: User,
    position: int | None = None,
) -> MediaPartnership:
    if not community.is_active:
        raise CommunityNotActive(f"{community} is not active.")

    with transaction.atomic():
        _lock_board(conference.id)
        if MediaPartnership.objects.filter(
            conference=conference, community=community
        ).exists():
            raise AlreadyInConference(f"{community} is already in {conference.code}.")

        partnership = MediaPartnership.objects.create(
            conference=conference, community=community
        )
        create_addition_admin_log_entry(
            added_by, partnership, change_message="Added to the conference."
        )
        _place(partnership, status=partnership.status, position=position)

    return partnership


def _lock_board(conference_id: int) -> None:
    # Changes to a board run one at a time. An empty board has no partnership
    # rows to lock, so the conference row is locked first.
    Conference.objects.select_for_update().filter(pk=conference_id).first()
    # Locking in pk order avoids deadlocks between two changes.
    list(
        MediaPartnership.objects.select_for_update()
        .filter(conference_id=conference_id)
        .order_by("pk")
    )


def _place(
    partnership: MediaPartnership,
    *,
    status: MediaPartnershipStatus,
    position: int | None,
) -> None:
    column = list(
        MediaPartnership.objects.filter(
            conference_id=partnership.conference_id, status=status
        )
        .exclude(pk=partnership.pk)
        .order_by("position", "id")
    )
    if position is None:
        position = len(column)
    column.insert(max(0, min(position, len(column))), partnership)
    now = timezone.now()
    moved = []
    for index, item in enumerate(column):
        if item.position != index:
            item.position = index
            item.modified = now
            moved.append(item)

    # bulk_update writes only these fields, so it cannot overwrite the status.
    MediaPartnership.objects.bulk_update(moved, ["position", "modified"])
