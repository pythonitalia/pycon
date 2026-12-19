from strawberry.permission import BasePermission

from api.models import APIToken
from voting.helpers import check_if_user_can_vote


class IsAuthenticated(BasePermission):
    message = "User not logged in"

    def has_permission(self, source, info, **kwargs):
        return info.context.request.user.is_authenticated


class HasTokenPermission(BasePermission):
    message = "Invalid or no token provided"

    def has_permission(self, source, info, **kwargs):
        token = info.context.request.headers.get("X-Backend-Token")

        if token:
            return APIToken.objects.filter(token=token).exists()

        return False


class IsStaffPermission(BasePermission):
    message = "You need to be a staff user"

    def has_permission(self, source, info, **kwargs):
        user = info.context.request.user

        if not user.is_authenticated:
            return False

        return user.is_staff


class CanSeeSubmissions(BasePermission):
    message = "You need to have a ticket to see submissions"

    def has_permission(self, conference, info, *args, **kwargs):
        user = info.context.request.user

        if kwargs.get("only_accepted", False):
            return True

        if not user.is_authenticated:
            return False

        if info.context._user_can_vote is not None:
            return info.context._user_can_vote

        return check_if_user_can_vote(user, conference)


class HasConferencePermission(IsStaffPermission):
    permission: str

    def has_permission(self, source, info, **kwargs):
        if not super().has_permission(source, info, **kwargs):
            return False

        from conferences import models as conference_models

        input = kwargs.get("input")
        conference_id = kwargs.get(
            "conference_id", input.conference_id if input else None
        )
        if not str(conference_id).isdigit():
            return False

        conference = conference_models.Conference.objects.filter(
            id=conference_id
        ).first()
        if conference is None:
            return False

        user = info.context.request.user
        return user.has_perm(self.permission, conference)


class CanEditSchedule(HasConferencePermission):
    message = "Cannot edit schedule"
    permission = "schedule.change_scheduleitem"
