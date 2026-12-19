import threading
from datetime import UTC, datetime

import pytest
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Permission
from django.db import IntegrityError, connection

from conferences.tests.factories import ConferenceFactory
from languages.models import Language
from media_partners.board import (
    CannotAddPartnership,
    add_partnership,
    move_partnership,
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

BOARD_QUERY = """query Board($conferenceId: ID!) {
    mediaPartnershipBoard(conferenceId: $conferenceId) {
        statuses { value label }
        partnerships {
            id
            status
            position
            communityName
            languageCode
            kind
            assigneeId
            assigneeName
            contactEmails
            allowedStatuses
        }
    }
}"""

MOVE_MUTATION = """mutation Move($input: MoveMediaPartnershipInput!) {
    moveMediaPartnership(input: $input) {
        __typename
        ... on MediaPartnershipBoard { partnerships { communityName status } }
        ... on MoveMediaPartnershipError { message }
    }
}"""


def _move(client, partnership, status, position, conference_id=None):
    return client.query(
        MOVE_MUTATION,
        variables={
            "input": {
                "conferenceId": conference_id or partnership.conference_id,
                "id": partnership.id,
                "status": status,
                "position": position,
            }
        },
    )


def _column(conference, status):
    return list(
        MediaPartnership.objects.filter(conference=conference, status=status)
        .order_by("position")
        .values_list("community__name", flat=True)
    )


def test_board_lists_the_partnerships_of_the_conference(
    admin_graphql_api_client, admin_superuser
):
    admin_graphql_api_client.force_login(admin_superuser)
    conference = ConferenceFactory()
    partnership = MediaPartnershipFactory(
        conference=conference,
        community=CommunityFactory(
            name="PyBari", language=Language.objects.get(code="it")
        ),
        assignee=UserFactory(full_name="Ada Lovelace", is_staff=True),
        status=Status.CONTACTED,
    )
    CommunityContactFactory(community=partnership.community, email="ada@pybari.it")
    CommunityContactFactory(community=partnership.community, email="")
    unassigned = MediaPartnershipFactory(
        conference=conference,
        community=CommunityFactory(
            name="GrUSP", language=None, kind=Community.Kind.DIVERSITY
        ),
        status=Status.FOLLOW_UP_SENT,
        position=1,
    )
    MediaPartnershipFactory()

    resp = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": conference.id}
    )

    assert not resp.get("errors")
    board = resp["data"]["mediaPartnershipBoard"]
    assert board["statuses"][0] == {"value": "TO_CONTACT", "label": "To contact"}
    assert [status["value"] for status in board["statuses"]] == [
        "TO_CONTACT",
        "CONTACTED",
        "NO_REPLY",
        "ACCEPTED",
        "PUBLISHED",
        "FOLLOW_UP_SENT",
        "DECLINED",
    ]
    assert board["partnerships"] == [
        {
            "id": str(partnership.id),
            "status": "CONTACTED",
            "position": 0,
            "communityName": "PyBari",
            "languageCode": "it",
            "kind": "OTHER",
            "assigneeId": str(partnership.assignee_id),
            "assigneeName": "Ada Lovelace",
            "contactEmails": ["ada@pybari.it"],
            "allowedStatuses": [
                "ACCEPTED",
                "CONTACTED",
                "DECLINED",
                "NO_REPLY",
                "TO_CONTACT",
            ],
        },
        {
            "id": str(unassigned.id),
            "status": "FOLLOW_UP_SENT",
            "position": 1,
            "communityName": "GrUSP",
            "languageCode": "",
            "kind": "DIVERSITY",
            "assigneeId": None,
            "assigneeName": "",
            "contactEmails": [],
            "allowedStatuses": ["FOLLOW_UP_SENT"],
        },
    ]


@pytest.mark.parametrize("conference_id", ["abc", "²", "999999"])
def test_board_of_a_conference_that_does_not_exist_is_denied(
    admin_graphql_api_client, admin_superuser, conference_id
):
    admin_graphql_api_client.force_login(admin_superuser)

    board = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": conference_id}
    )

    assert board["errors"][0]["message"] == "Cannot edit media partners"


@pytest.mark.parametrize("is_staff", [True, False])
def test_board_needs_permission_to_change_media_partnerships(
    admin_graphql_api_client, is_staff
):
    admin_graphql_api_client.force_login(UserFactory(is_staff=is_staff))
    partnership = MediaPartnershipFactory()

    board = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": partnership.conference_id}
    )
    move = _move(admin_graphql_api_client, partnership, "CONTACTED", 0)

    assert board["errors"][0]["message"] == "Cannot edit media partners"
    assert move["errors"][0]["message"] == "Cannot edit media partners"
    partnership.refresh_from_db()
    assert partnership.status == Status.TO_CONTACT


def test_board_is_limited_to_the_conferences_the_user_administers(
    admin_graphql_api_client, admin_user
):
    admin_user.user_permissions.add(
        Permission.objects.get(codename="change_mediapartnership")
    )
    own = MediaPartnershipFactory()
    other = MediaPartnershipFactory()
    admin_user.admin_conferences.add(own.conference_id)
    admin_graphql_api_client.force_login(admin_user)

    own_board = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": own.conference_id}
    )
    own_move = _move(admin_graphql_api_client, own, "CONTACTED", 0)
    other_board = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": other.conference_id}
    )
    other_move = _move(admin_graphql_api_client, other, "CONTACTED", 0)

    assert not own_board.get("errors")
    assert not own_move.get("errors")
    assert other_board["errors"][0]["message"] == "Cannot edit media partners"
    assert other_move["errors"][0]["message"] == "Cannot edit media partners"
    other.refresh_from_db()
    assert other.status == Status.TO_CONTACT


def test_moving_a_card_changes_status_and_order(
    admin_graphql_api_client, admin_superuser
):
    admin_graphql_api_client.force_login(admin_superuser)
    conference = ConferenceFactory()
    for position, name in enumerate(["GrUSP", "PyRoma"]):
        MediaPartnershipFactory(
            conference=conference,
            community=CommunityFactory(name=name),
            status=Status.CONTACTED,
            position=position,
        )
    pybari = MediaPartnershipFactory(
        conference=conference, community=CommunityFactory(name="PyBari")
    )

    resp = _move(admin_graphql_api_client, pybari, "CONTACTED", 1)

    assert not resp.get("errors")
    assert resp["data"]["moveMediaPartnership"]["partnerships"] == [
        {"communityName": name, "status": "CONTACTED"}
        for name in ["GrUSP", "PyBari", "PyRoma"]
    ]
    assert _column(conference, Status.CONTACTED) == ["GrUSP", "PyBari", "PyRoma"]
    assert _column(conference, Status.TO_CONTACT) == []
    assert LogEntry.objects.get().object_id == str(pybari.id)
    pyroma = MediaPartnership.objects.get(community__name="PyRoma")

    _move(admin_graphql_api_client, pybari, "CONTACTED", 0)

    assert _column(conference, Status.CONTACTED) == ["PyBari", "GrUSP", "PyRoma"]
    assert MediaPartnership.objects.get(pk=pyroma.pk).modified == pyroma.modified


@pytest.mark.parametrize(
    ("position", "order"),
    [(-1, ["PyBari", "GrUSP", "PyRoma"]), (99, ["GrUSP", "PyRoma", "PyBari"])],
)
def test_a_position_out_of_range_goes_to_the_nearest_end(
    admin_graphql_api_client, admin_superuser, position, order
):
    admin_graphql_api_client.force_login(admin_superuser)
    conference = ConferenceFactory()
    for index, name in enumerate(["GrUSP", "PyRoma", "PyBari"]):
        MediaPartnershipFactory(
            conference=conference,
            community=CommunityFactory(name=name),
            position=index,
        )
    pybari = MediaPartnership.objects.get(community__name="PyBari")

    _move(admin_graphql_api_client, pybari, "TO_CONTACT", position)

    assert _column(conference, Status.TO_CONTACT) == order


def test_a_refused_move_is_an_error_and_changes_nothing(
    admin_graphql_api_client, admin_superuser
):
    admin_graphql_api_client.force_login(admin_superuser)
    partnership = MediaPartnershipFactory(position=3)
    other_conference = ConferenceFactory()

    not_allowed = _move(admin_graphql_api_client, partnership, "PUBLISHED", 0)
    other_conference_move = _move(
        admin_graphql_api_client,
        partnership,
        "CONTACTED",
        0,
        conference_id=other_conference.id,
    )
    malformed_ids = [
        admin_graphql_api_client.query(
            MOVE_MUTATION,
            variables={
                "input": {
                    "conferenceId": partnership.conference_id,
                    "id": malformed_id,
                    "status": "CONTACTED",
                    "position": 0,
                }
            },
        )
        for malformed_id in ["abc", "²"]
    ]

    assert not_allowed["data"]["moveMediaPartnership"] == {
        "__typename": "MoveMediaPartnershipError",
        "message": f"{partnership} cannot go from To contact to "
        "Published on the website",
    }
    not_found = {
        "__typename": "MoveMediaPartnershipError",
        "message": "This media partnership is not in this conference.",
    }
    assert other_conference_move["data"]["moveMediaPartnership"] == not_found
    assert [resp["data"]["moveMediaPartnership"] for resp in malformed_ids] == [
        not_found,
        not_found,
    ]
    partnership.refresh_from_db()
    assert partnership.status == Status.TO_CONTACT
    assert partnership.position == 3


def test_a_partnership_deleted_during_the_move_is_not_found(
    admin_graphql_api_client, admin_superuser, mocker
):
    admin_graphql_api_client.force_login(admin_superuser)
    partnership = MediaPartnershipFactory()
    mocker.patch.object(
        MediaPartnership, "refresh_from_db", side_effect=MediaPartnership.DoesNotExist
    )

    resp = _move(admin_graphql_api_client, partnership, "CONTACTED", 0)

    assert resp["data"]["moveMediaPartnership"]["message"] == (
        "This media partnership is not in this conference."
    )


def test_a_move_reads_the_position_after_waiting_for_the_lock(admin_superuser):
    conference = ConferenceFactory()
    for index, name in enumerate(["GrUSP", "PyRoma", "PyBari"]):
        MediaPartnershipFactory(
            conference=conference,
            community=CommunityFactory(name=name),
            position=index,
        )
    pybari = MediaPartnership.objects.get(community__name="PyBari")
    stale_pybari = MediaPartnership.objects.get(pk=pybari.pk)
    move_partnership(
        pybari, status=Status.TO_CONTACT, position=0, moved_by=admin_superuser
    )

    move_partnership(
        stale_pybari, status=Status.TO_CONTACT, position=2, moved_by=admin_superuser
    )

    assert list(
        MediaPartnership.objects.filter(conference=conference)
        .order_by("position")
        .values_list("community__name", "position")
    ) == [("GrUSP", 0), ("PyRoma", 1), ("PyBari", 2)]


COMMUNITIES_QUERY = """query Board($conferenceId: ID!) {
    mediaPartnershipBoard(conferenceId: $conferenceId) {
        communities {
            id
            name
            kind
            languageCode
            lastConferenceCode
            lastStatus
            editions { conferenceCode status isPublished }
        }
        kinds { value label }
        partnerConferences
        canAddPartnerships
    }
}"""

ADD_MUTATION = """mutation Add($input: AddMediaPartnershipInput!) {
    addMediaPartnership(input: $input) {
        __typename
        ... on MediaPartnershipBoard {
            partnerships { communityName status }
            communities { name }
        }
        ... on AddMediaPartnershipError { message }
    }
}"""


def _add(client, conference, community_id, position=0):
    return client.query(
        ADD_MUTATION,
        variables={
            "input": {
                "conferenceId": conference.id,
                "communityId": community_id,
                "position": position,
            }
        },
    )


def test_board_lists_the_active_communities_not_yet_in_the_conference(
    admin_graphql_api_client, admin_superuser
):
    admin_graphql_api_client.force_login(admin_superuser)
    conference = ConferenceFactory()
    MediaPartnershipFactory(conference=conference)
    pybari = CommunityFactory(
        name="PyBari",
        language=Language.objects.get(code="it"),
        kind=Community.Kind.PYTHON_COMMUNITY,
    )
    MediaPartnershipFactory(
        community=pybari,
        conference=ConferenceFactory(
            code="pycon2026", start=datetime(2026, 5, 27, tzinfo=UTC)
        ),
        status=Status.PUBLISHED,
    )
    MediaPartnershipFactory(
        community=pybari,
        conference=ConferenceFactory(
            code="pycon2025", start=datetime(2025, 5, 28, tzinfo=UTC)
        ),
        status=Status.DECLINED,
    )
    ConferenceFactory(code="pycon2024")
    grusp = CommunityFactory(name="grusp", language=None)
    CommunityFactory(name="Inactive", is_active=False)

    resp = admin_graphql_api_client.query(
        COMMUNITIES_QUERY, variables={"conferenceId": conference.id}
    )

    assert not resp.get("errors")
    board = resp["data"]["mediaPartnershipBoard"]
    assert board["canAddPartnerships"]
    assert board["kinds"][0] == {
        "value": "PYTHON_COMMUNITY",
        "label": "Python community",
    }
    assert board["partnerConferences"] == ["pycon2026", "pycon2025"]
    assert board["communities"] == [
        {
            "id": str(grusp.id),
            "name": "grusp",
            "kind": "OTHER",
            "languageCode": "",
            "lastConferenceCode": "",
            "lastStatus": None,
            "editions": [],
        },
        {
            "id": str(pybari.id),
            "name": "PyBari",
            "kind": "PYTHON_COMMUNITY",
            "languageCode": "it",
            "lastConferenceCode": "pycon2026",
            "lastStatus": "PUBLISHED",
            "editions": [
                {
                    "conferenceCode": "pycon2026",
                    "status": "PUBLISHED",
                    "isPublished": True,
                },
                {
                    "conferenceCode": "pycon2025",
                    "status": "DECLINED",
                    "isPublished": False,
                },
            ],
        },
    ]


def test_adding_a_community_puts_it_in_to_contact_at_the_position(
    admin_graphql_api_client, admin_superuser
):
    admin_graphql_api_client.force_login(admin_superuser)
    conference = ConferenceFactory()
    for position, name in enumerate(["GrUSP", "PyRoma"]):
        MediaPartnershipFactory(
            conference=conference,
            community=CommunityFactory(name=name),
            position=position,
        )
    pybari = CommunityFactory(name="PyBari")

    resp = _add(admin_graphql_api_client, conference, pybari.id, position=1)

    assert not resp.get("errors")
    board = resp["data"]["addMediaPartnership"]
    assert board["partnerships"] == [
        {"communityName": name, "status": "TO_CONTACT"}
        for name in ["GrUSP", "PyBari", "PyRoma"]
    ]
    assert board["communities"] == []
    assert _column(conference, Status.TO_CONTACT) == ["GrUSP", "PyBari", "PyRoma"]
    assert LogEntry.objects.get().object_id == str(
        MediaPartnership.objects.get(community=pybari).id
    )


def test_a_community_that_cannot_be_added_is_an_error(
    admin_graphql_api_client, admin_superuser
):
    admin_graphql_api_client.force_login(admin_superuser)
    partnership = MediaPartnershipFactory()
    conference = partnership.conference
    inactive = CommunityFactory(name="Closed", is_active=False)

    messages = [
        _add(admin_graphql_api_client, conference, community_id)["data"][
            "addMediaPartnership"
        ]["message"]
        for community_id in [inactive.id, partnership.community_id, "999999", "²"]
    ]

    assert messages == [
        "Closed is not active.",
        f"{partnership.community} is already in {conference.code}.",
        "This community does not exist.",
        "This community does not exist.",
    ]
    assert MediaPartnership.objects.count() == 1


def test_adding_needs_permission_to_add_partnerships(
    admin_graphql_api_client, admin_user
):
    admin_user.user_permissions.add(
        Permission.objects.get(codename="change_mediapartnership")
    )
    conference = ConferenceFactory()
    admin_user.admin_conferences.add(conference.id)
    community = CommunityFactory()
    past = MediaPartnershipFactory(community=community)
    admin_graphql_api_client.force_login(admin_user)

    def board():
        return admin_graphql_api_client.query(
            COMMUNITIES_QUERY, variables={"conferenceId": conference.id}
        )["data"]["mediaPartnershipBoard"]

    board_without_add = board()
    denied = _add(admin_graphql_api_client, conference, community.id)
    admin_user.user_permissions.add(
        Permission.objects.get(codename="add_mediapartnership")
    )
    admin_graphql_api_client.force_login(type(admin_user).objects.get(pk=admin_user.pk))
    board_with_add = board()
    allowed = _add(admin_graphql_api_client, conference, community.id)

    assert board_without_add["canAddPartnerships"] is False
    assert board_without_add["communities"] == []
    assert board_without_add["partnerConferences"] == []
    assert board_with_add["canAddPartnerships"] is True
    assert board_with_add["communities"][0]["id"] == str(community.id)
    assert board_with_add["partnerConferences"] == [past.conference.code]
    assert denied["errors"][0]["message"] == "Cannot add media partners"
    assert allowed["data"]["addMediaPartnership"]["__typename"] == (
        "MediaPartnershipBoard"
    )


@pytest.mark.django_db(transaction=True)
def test_two_adds_on_an_empty_board_run_one_after_the_other(mocker):
    conference = ConferenceFactory()
    community = CommunityFactory()
    user = UserFactory(is_staff=True)
    first_is_saving = threading.Event()
    finish_first = threading.Event()

    def hold_first_add(*args, **kwargs):
        first_is_saving.set()
        finish_first.wait(timeout=5)

    mocker.patch(
        "media_partners.board.create_addition_admin_log_entry",
        side_effect=hold_first_add,
    )
    results = {}

    def add(name):
        try:
            add_partnership(
                conference=conference, community=community, position=0, added_by=user
            )
            results[name] = "added"
        except (CannotAddPartnership, IntegrityError) as e:
            results[name] = type(e).__name__
        finally:
            connection.close()

    first = threading.Thread(target=add, args=["first"])
    first.start()
    first_is_saving.wait(timeout=5)
    second = threading.Thread(target=add, args=["second"])
    second.start()
    second.join(timeout=0.5)
    finish_first.set()
    first.join(timeout=5)
    second.join(timeout=5)

    assert results == {"first": "added", "second": "CannotAddPartnership"}
    assert MediaPartnership.objects.count() == 1


INVITE_MUTATION = """mutation Invite($input: SendMediaPartnerInvitationInput!) {
    sendMediaPartnerInvitation(input: $input) {
        __typename
        ... on MediaPartnershipBoard { partnerships { communityName status } }
        ... on SendMediaPartnerInvitationError { message }
    }
}"""


def _invite(client, conference_id, partnership_id):
    return client.query(
        INVITE_MUTATION,
        variables={"input": {"conferenceId": conference_id, "id": partnership_id}},
    )


def test_sending_the_invitation_moves_the_card_to_the_top_of_contacted(
    admin_graphql_api_client, admin_superuser, sent_emails
):
    admin_graphql_api_client.force_login(admin_superuser)
    conference = ConferenceFactory()
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.media_partner_invitation,
    )
    MediaPartnershipFactory(
        conference=conference,
        community=CommunityFactory(name="GrUSP"),
        status=Status.CONTACTED,
    )
    pybari = MediaPartnershipFactory(
        conference=conference, community=CommunityFactory(name="PyBari"), position=2
    )
    CommunityContactFactory(community=pybari.community, email="ada@pybari.it")

    resp = _invite(admin_graphql_api_client, conference.id, pybari.id)

    assert not resp.get("errors")
    assert resp["data"]["sendMediaPartnerInvitation"]["partnerships"] == [
        {"communityName": "PyBari", "status": "CONTACTED"},
        {"communityName": "GrUSP", "status": "CONTACTED"},
    ]
    assert sent_emails().get().recipient_email == "ada@pybari.it"


def test_an_invitation_that_cannot_be_sent_is_an_error(
    admin_graphql_api_client, admin_superuser, sent_emails
):
    admin_graphql_api_client.force_login(admin_superuser)
    no_contacts = MediaPartnershipFactory(community=CommunityFactory(name="PyBari"))
    accepted = MediaPartnershipFactory(
        conference=no_contacts.conference, status=Status.ACCEPTED
    )
    CommunityContactFactory(community=accepted.community)
    EmailTemplateFactory(
        conference=no_contacts.conference,
        identifier=EmailTemplateIdentifier.media_partner_invitation,
    )
    elsewhere = MediaPartnershipFactory()
    conference_id = no_contacts.conference_id

    messages = [
        _invite(admin_graphql_api_client, conference_id, partnership_id)["data"][
            "sendMediaPartnerInvitation"
        ]["message"]
        for partnership_id in [no_contacts.id, accepted.id, elsewhere.id, "²"]
    ]

    not_found = "This media partnership is not in this conference."
    assert messages == [
        "PyBari has no contact with an email.",
        f"{accepted} cannot go from Accepted to Contacted",
        not_found,
        not_found,
    ]
    assert not sent_emails().exists()
