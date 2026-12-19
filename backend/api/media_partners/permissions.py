from api.permissions import HasConferencePermission


class CanEditMediaPartners(HasConferencePermission):
    message = "Cannot edit media partners"
    permission = "media_partners.change_mediapartnership"
