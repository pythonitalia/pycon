from datetime import UTC, datetime

import pytest
from django.contrib.admin import site
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.template.response import TemplateResponse
from django.urls import reverse

from conferences.tests.factories import ConferenceFactory
from media_partners.admin import (
    AssignedToMeFilter,
    CommunityAdmin,
    LastEditionStatusFilter,
    MediaPartnershipAdmin,
    NotInConferenceFilter,
    PartnerInFilter,
    add_to_conference,
    assign_to_me,
    mark_as_accepted,
    mark_as_contacted,
    mark_as_declined,
    mark_as_no_reply,
    mark_as_to_contact,
    send_invitation_email,
)
from media_partners.models import Community, MediaPartnership
from media_partners.tests.factories import (
    CommunityContactFactory,
    CommunityFactory,
    MediaPartnershipFactory,
)
from notifications.models import EmailTemplateIdentifier
from notifications.tests.factories import EmailTemplateFactory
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
    movable = MediaPartnershipFactory.create_batch(2, status=from_status, position=5)
    waiting = MediaPartnershipFactory(
        conference=movable[0].conference, status=to_status, position=0
    )
    stuck = MediaPartnershipFactory(status=Status.FOLLOW_UP_SENT)
    request = rf.get("/")
    request.user = admin_user

    action(None, request, MediaPartnership.objects.exclude(pk=waiting.pk))

    for partnership in movable:
        partnership.refresh_from_db()
        assert partnership.status == to_status
        assert LogEntry.objects.get(object_id=str(partnership.pk)).user == admin_user
    waiting.refresh_from_db()
    assert (movable[0].position, waiting.position) == (0, 1)
    stuck.refresh_from_db()
    assert stuck.status == Status.FOLLOW_UP_SENT
    mock_messages.error.assert_called_once()
    mock_messages.success.assert_called_once_with(
        request, f"Marked 2 media partnerships as {to_status.label.lower()}."
    )


def test_send_invitation_email_reports_each_community_it_skips(rf, mocker, admin_user):
    mock_messages = mocker.patch("media_partners.admin.messages")
    ready = MediaPartnershipFactory()
    CommunityContactFactory(community=ready.community)
    EmailTemplateFactory(
        conference=ready.conference,
        identifier=EmailTemplateIdentifier.media_partner_invitation,
    )
    MediaPartnershipFactory(conference=ready.conference)
    request = rf.get("/")
    request.user = admin_user

    send_invitation_email(None, request, MediaPartnership.objects.all())

    ready.refresh_from_db()
    assert ready.status == Status.CONTACTED
    mock_messages.error.assert_called_once()
    mock_messages.success.assert_called_once_with(
        request, "Sent the invitation to 1 communities."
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


def test_community_list_shows_the_last_edition(rf, admin_user):
    community = CommunityFactory()
    MediaPartnershipFactory(
        community=community,
        conference=ConferenceFactory(
            code="old", start=datetime(2025, 5, 1, tzinfo=UTC)
        ),
        status=Status.PUBLISHED,
    )
    MediaPartnershipFactory(
        community=community,
        conference=ConferenceFactory(
            code="new", start=datetime(2026, 5, 1, tzinfo=UTC)
        ),
        status=Status.DECLINED,
    )
    MediaPartnershipFactory(
        community=community,
        conference=ConferenceFactory(code="undated", start=None, end=None),
    )
    never_partner = CommunityFactory()
    model_admin = CommunityAdmin(Community, site)
    request = rf.get("/")
    request.user = admin_user

    rows = {c: model_admin.last_edition(c) for c in model_admin.get_queryset(request)}

    assert rows == {community: "new: Declined", never_partner: "-"}


def test_not_in_conference_filter(rf, admin_user):
    partnership = MediaPartnershipFactory()
    other = CommunityFactory()
    request = rf.get("/")
    request.user = admin_user

    list_filter = NotInConferenceFilter(
        request,
        {"not_in_conference": [str(partnership.conference_id)]},
        Community,
        None,
    )

    assert set(list_filter.queryset(request, Community.objects.all())) == {other}


def test_partner_in_filter(rf, admin_user):
    partnership = MediaPartnershipFactory(status=Status.DECLINED)
    MediaPartnershipFactory()
    CommunityFactory()
    request = rf.get("/")
    request.user = admin_user

    list_filter = PartnerInFilter(
        request, {"partner_in": [str(partnership.conference_id)]}, Community, None
    )

    assert list(list_filter.queryset(request, Community.objects.all())) == [
        partnership.community
    ]


def test_last_edition_status_filter_looks_only_at_the_last_edition(rf, admin_user):
    old = ConferenceFactory(start=datetime(2025, 5, 1, tzinfo=UTC))
    new = ConferenceFactory(start=datetime(2026, 5, 1, tzinfo=UTC))
    published_last = CommunityFactory()
    MediaPartnershipFactory(
        community=published_last, conference=new, status=Status.PUBLISHED
    )
    published_before = CommunityFactory()
    MediaPartnershipFactory(
        community=published_before, conference=old, status=Status.PUBLISHED
    )
    MediaPartnershipFactory(
        community=published_before, conference=new, status=Status.DECLINED
    )
    CommunityFactory()
    model_admin = CommunityAdmin(Community, site)
    request = rf.get("/")
    request.user = admin_user

    list_filter = LastEditionStatusFilter(
        request, {"last_status": [Status.PUBLISHED]}, Community, model_admin
    )

    assert list(list_filter.queryset(request, model_admin.get_queryset(request))) == [
        published_last
    ]


def test_add_to_conference_creates_to_contact_partnerships(rf, mocker, admin_user):
    mock_messages = mocker.patch("media_partners.admin.messages")
    conference = ConferenceFactory(code="pycon2027")
    new = CommunityFactory()
    waiting = MediaPartnershipFactory(conference=conference, position=0)
    already_in = MediaPartnershipFactory(conference=conference, status=Status.ACCEPTED)
    CommunityFactory(is_active=False)
    request = rf.post("/", {"apply": "1", "conference": conference.pk})
    request.user = admin_user

    add_to_conference(CommunityAdmin(Community, site), request, Community.objects.all())

    assert set(
        MediaPartnership.objects.values_list("community", "status", "position")
    ) == {
        (waiting.community_id, Status.TO_CONTACT, 0),
        (new.id, Status.TO_CONTACT, 1),
        (already_in.community_id, Status.ACCEPTED, 0),
    }
    assert LogEntry.objects.get().user == admin_user
    mock_messages.success.assert_called_once_with(
        request,
        "Added 1 community to pycon2027. Skipped: 2 already in it, 1 inactive.",
    )


@pytest.mark.parametrize("data", [{}, {"apply": "1"}])
def test_add_to_conference_asks_for_the_conference_first(rf, admin_user, data):
    CommunityFactory()
    request = rf.post("/", data)
    request.user = admin_user

    response = add_to_conference(
        CommunityAdmin(Community, site), request, Community.objects.all()
    )

    assert isinstance(response, TemplateResponse)
    assert not MediaPartnership.objects.exists()


def test_add_to_conference_needs_permission_to_add_partnerships(rf):
    model_admin = CommunityAdmin(Community, site)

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

    assert "add_to_conference" in actions_for("view_community", "add_mediapartnership")
    assert "add_to_conference" not in actions_for("view_community", "change_community")


def _board(rf, user, conference_id):
    request = rf.get("/")
    request.user = user
    return MediaPartnershipAdmin(MediaPartnership, site).board_view(
        request, conference_id
    )


def test_board_opens_the_conference(rf, admin_superuser):
    conference = ConferenceFactory()

    response = _board(rf, admin_superuser, conference.id)

    assert response.template_name == "astro/media-partnership-board.html"
    assert response.context_data["conference_id"] == conference.id
    assert response.context_data["breadcrumbs"][-1]["title"] == (
        f"Board: {conference.name}"
    )
    with pytest.raises(Http404):
        _board(rf, admin_superuser, conference.id + 1)


def test_board_needs_permission_on_the_conference(rf, admin_user):
    admin_user.user_permissions.add(
        Permission.objects.get(codename="change_mediapartnership")
    )
    own = ConferenceFactory()
    other = ConferenceFactory()
    admin_user.admin_conferences.add(own.id)

    response = _board(rf, admin_user, own.id)

    assert response.context_data["conference_id"] == own.id
    with pytest.raises(PermissionDenied):
        _board(rf, admin_user, other.id)
