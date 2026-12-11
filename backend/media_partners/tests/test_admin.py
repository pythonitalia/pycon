import pytest
from django.contrib.admin import site
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Permission
from django.urls import reverse

from media_partners.admin import (
    AssignedToMeFilter,
    CommunityAdmin,
    MediaPartnershipAdmin,
    assign_to_me,
    mark_as_accepted,
    mark_as_contacted,
    mark_as_declined,
    mark_as_no_reply,
    mark_as_to_contact,
)
from media_partners.models import Community, MediaPartnership
from media_partners.tests.factories import CommunityFactory, MediaPartnershipFactory
from users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

Status = MediaPartnership.Status


@pytest.mark.parametrize(
    ("action", "from_status", "to_status"),
    [
        (mark_as_to_contact, Status.CONTACTED, Status.TO_CONTACT),
        (mark_as_contacted, Status.TO_CONTACT, Status.CONTACTED),
        (mark_as_accepted, Status.CONTACTED, Status.ACCEPTED),
        (mark_as_declined, Status.CONTACTED, Status.DECLINED),
        (mark_as_no_reply, Status.CONTACTED, Status.NO_REPLY),
    ],
)
def test_transition_actions_move_only_partnerships_that_can_move(
    rf, mocker, admin_user, action, from_status, to_status
):
    mock_messages = mocker.patch("media_partners.admin.messages")
    movable = MediaPartnershipFactory.create_batch(2, status=from_status)
    stuck = MediaPartnershipFactory(status=Status.FOLLOW_UP_SENT)
    request = rf.get("/")
    request.user = admin_user

    action(None, request, MediaPartnership.objects.all())

    for partnership in movable:
        partnership.refresh_from_db()
        assert partnership.status == to_status
        assert LogEntry.objects.get(object_id=str(partnership.pk)).user == admin_user
    stuck.refresh_from_db()
    assert stuck.status == Status.FOLLOW_UP_SENT
    mock_messages.error.assert_called_once()
    mock_messages.success.assert_called_once_with(
        request, f"Marked 2 media partnerships as {to_status.label.lower()}."
    )


def test_assign_to_me(rf, mocker, admin_user):
    mocker.patch("media_partners.admin.messages")
    partnership = MediaPartnershipFactory(assignee=UserFactory())
    request = rf.get("/")
    request.user = admin_user

    assign_to_me(None, request, MediaPartnership.objects.all())

    partnership.refresh_from_db()
    assert partnership.assignee == admin_user
    assert LogEntry.objects.get().object_id == str(partnership.pk)


def test_assigned_to_me_filter(rf, admin_user):
    mine = MediaPartnershipFactory(assignee=admin_user)
    other = MediaPartnershipFactory(assignee=UserFactory())
    request = rf.get("/")
    request.user = admin_user

    def filtered(params):
        list_filter = AssignedToMeFilter(request, params, MediaPartnership, None)
        return set(list_filter.queryset(request, MediaPartnership.objects.all()))

    assert filtered({"assigned_to_me": ["yes"]}) == {mine}
    assert filtered({}) == {mine, other}


def test_actions_need_change_permission(rf):
    model_admin = MediaPartnershipAdmin(MediaPartnership, site)

    def actions_for(*codenames):
        user = UserFactory(is_staff=True)
        user.user_permissions.add(
            *Permission.objects.filter(
                content_type__app_label="media_partners", codename__in=codenames
            )
        )
        request = rf.get("/")
        request.user = user
        return set(model_admin.get_actions(request))

    can_change = actions_for("view_mediapartnership", "change_mediapartnership")
    can_only_view = actions_for("view_mediapartnership")

    assert {"assign_to_me", "mark_as_accepted"} <= can_change
    assert not can_only_view & {"assign_to_me", "mark_as_accepted"}


def test_community_autocomplete_offers_only_active_communities(rf):
    active = CommunityFactory(is_active=True)
    inactive = CommunityFactory(is_active=False)
    model_admin = CommunityAdmin(Community, site)

    def search(path):
        queryset, _ = model_admin.get_search_results(
            rf.get(path), Community.objects.all(), ""
        )
        return set(queryset)

    assert search(reverse("admin:autocomplete")) == {active}
    assert search(reverse("admin:media_partners_community_changelist")) == {
        active,
        inactive,
    }
