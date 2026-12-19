from django.db import transaction

from media_partners.models import MediaPartnership


def move_partnership(partnership: MediaPartnership, *, status, position, moved_by):
    with transaction.atomic():
        # Moves within a conference run one at a time, so positions never overlap.
        list(
            MediaPartnership.objects.select_for_update().filter(
                conference_id=partnership.conference_id
            )
        )
        partnership.refresh_from_db(fields=["status"])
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
        for index, item in enumerate(column):
            item.position = index

        # bulk_update writes only position, so it cannot overwrite the status.
        MediaPartnership.objects.bulk_update(column, ["position"])
