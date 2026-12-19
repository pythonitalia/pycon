import pytest

from conferences.tests.factories import ConferenceFactory
from languages.models import Language
from media_partners.models import MediaPartnership
from media_partners.tests.factories import CommunityFactory, MediaPartnershipFactory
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
            assigneeName
            allowedStatuses
        }
    }
}"""

MOVE_MUTATION = """mutation Move($input: MoveMediaPartnershipInput!) {
    moveMediaPartnership(input: $input) { id status position }
}"""


def _move(client, partnership, status, position):
    return client.query(
        MOVE_MUTATION,
        variables={
            "input": {
                "conferenceId": partnership.conference_id,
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
    MediaPartnershipFactory()

    resp = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": conference.id}
    )

    assert not resp.get("errors")
    board = resp["data"]["mediaPartnershipBoard"]
    assert board["statuses"][0] == {"value": "to_contact", "label": "To contact"}
    assert board["partnerships"] == [
        {
            "id": str(partnership.id),
            "status": "contacted",
            "position": 0,
            "communityName": "PyBari",
            "languageCode": "it",
            "assigneeName": "Ada Lovelace",
            "allowedStatuses": ["accepted", "declined", "no_reply", "to_contact"],
        }
    ]


def test_board_needs_permission_to_change_media_partnerships(
    admin_graphql_api_client,
):
    admin_graphql_api_client.force_login(UserFactory(is_staff=True))
    partnership = MediaPartnershipFactory()

    board = admin_graphql_api_client.query(
        BOARD_QUERY, variables={"conferenceId": partnership.conference_id}
    )
    move = _move(admin_graphql_api_client, partnership, "contacted", 0)

    assert board["errors"][0]["message"] == "Cannot edit media partners"
    assert move["errors"][0]["message"] == "Cannot edit media partners"
    partnership.refresh_from_db()
    assert partnership.status == Status.TO_CONTACT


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

    resp = _move(admin_graphql_api_client, pybari, "contacted", 1)

    assert not resp.get("errors")
    assert resp["data"]["moveMediaPartnership"]["status"] == "contacted"
    assert _column(conference, Status.CONTACTED) == ["GrUSP", "PyBari", "PyRoma"]
    assert _column(conference, Status.TO_CONTACT) == []

    resp = _move(admin_graphql_api_client, pybari, "contacted", 0)

    assert _column(conference, Status.CONTACTED) == ["PyBari", "GrUSP", "PyRoma"]


@pytest.mark.parametrize("status", ["published", "not_a_status"])
def test_a_move_the_status_rules_do_not_allow_changes_nothing(
    admin_graphql_api_client, admin_superuser, status
):
    admin_graphql_api_client.force_login(admin_superuser)
    partnership = MediaPartnershipFactory(position=3)

    resp = _move(admin_graphql_api_client, partnership, status, 0)

    assert resp["errors"]
    partnership.refresh_from_db()
    assert partnership.status == Status.TO_CONTACT
    assert partnership.position == 3
