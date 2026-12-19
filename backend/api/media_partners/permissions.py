from api.permissions import IsStaffPermission


class CanEditMediaPartners(IsStaffPermission):
    message = "Cannot edit media partners"
    permission = "media_partners.change_mediapartnership"

    def has_permission(self, source, info, **kwargs):
        if not super().has_permission(source, info, **kwargs):
            return False

        from conferences import models as conference_models

        input = kwargs.get("input")
        conference_id = kwargs.get(
            "conference_id", input.conference_id if input else None
        )
        conference_id = str(conference_id)
        if not (conference_id.isascii() and conference_id.isdigit()):
            return False

        conference = conference_models.Conference.objects.filter(
            id=conference_id
        ).first()
        if conference is None:
            return False

        user = info.context.request.user
        return user.has_perm(self.permission, conference)


class CanAddMediaPartners(CanEditMediaPartners):
    message = "Cannot add media partners"
    permission = "media_partners.add_mediapartnership"
