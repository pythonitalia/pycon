from django.db import transaction
from django.utils import timezone

from media_partners.models import MediaPartnership, MediaPartnershipStatus
from users.models import User


def move_partnership(
    partnership: MediaPartnership,
    *,
    status: MediaPartnershipStatus,
    position: int,
    moved_by: User,
) -> None:
    with transaction.atomic():
        # Moves in a conference run one at a time; locking in pk order avoids
        # deadlocks between two moves.
        list(
            MediaPartnership.objects.select_for_update()
            .filter(conference_id=partnership.conference_id)
            .order_by("pk")
        )
        partnership.refresh_from_db(fields=["status", "position"])
        if status != partnership.status:
            partnership.transition_to(status, changed_by=moved_by)

        column = list(
            MediaPartnership.objects.filter(
                conference_id=partnership.conference_id, status=status
            )
            .exclude(pk=partnership.pk)
            .order_by("position", "id")
        )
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
