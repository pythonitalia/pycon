from strawberry.permission import BasePermission

from api.permissions import IsStaffPermission
from conferences.models import Conference


class CanEditMediaPartners(BasePermission):
    message = "Cannot edit media partners"

    def has_permission(self, source, info, **kwargs):
        if not IsStaffPermission().has_permission(source, info, **kwargs):
            return False

        input = kwargs.get("input")
        conference_id = kwargs.get(
            "conference_id", input.conference_id if input else None
        )
        if not str(conference_id).isdigit():
            return False

        conference = Conference.objects.filter(id=conference_id).first()
        if conference is None:
            return False

        user = info.context.request.user
        return user.has_perm("media_partners.change_mediapartnership", conference)
