from i18n.strings import LazyI18nString
from pytest import mark

from submissions.tests.factories import SubmissionCoSpeakerFactory, SubmissionFactory
from users.tests.factories import UserFactory

pytestmark = mark.django_db

INVITATION_QUERY = """
    query CoSpeakerInvitation($submissionId: ID!) {
        coSpeakerInvitation(submissionId: $submissionId) {
            id
            title(language: "en")
            speakerName
            accepted
        }
    }
"""

ACCEPT_MUTATION = """
    mutation AcceptCoSpeakerInvitation($submissionId: ID!) {
        acceptCoSpeakerInvitation(submissionId: $submissionId) {
            __typename
            ... on CoSpeakerInvitation {
                id
                accepted
            }
        }
    }
"""


VIEWERS = [
    ("linked", True),
    ("registered_after_invite", True),
    ("removed", False),
    ("speaker", False),
    ("other", False),
    ("same_email_as_linked_invite", False),
]


def _invitation(viewer):
    submission = SubmissionFactory(
        title=LazyI18nString({"en": "Async & you"}),
        speaker__full_name="",
        speaker__name="Marco",
    )
    if viewer == "registered_after_invite":
        co_speaker = SubmissionCoSpeakerFactory(
            submission=submission, user=None, email="Ester@Example.org"
        )
        user = UserFactory(email="ester@example.org")
    elif viewer == "same_email_as_linked_invite":
        co_speaker = SubmissionCoSpeakerFactory(
            submission=submission,
            user=UserFactory(email="linked-account@example.org"),
            email="ester@example.org",
        )
        user = UserFactory(email="Ester@Example.org")
    elif viewer == "removed":
        co_speaker = SubmissionCoSpeakerFactory(submission=submission, removed=True)
        user = co_speaker.user
    else:
        co_speaker = SubmissionCoSpeakerFactory(submission=submission)
        user = {
            "linked": co_speaker.user,
            "speaker": submission.speaker,
            "other": UserFactory(),
        }[viewer]
    return submission, co_speaker, user


@mark.parametrize(("viewer", "is_invited"), VIEWERS)
def test_co_speaker_invitation_is_shown_only_to_the_invited_user(
    graphql_client, viewer, is_invited
):
    submission, _, user = _invitation(viewer)
    graphql_client.force_login(user)

    response = graphql_client.query(
        INVITATION_QUERY, variables={"submissionId": submission.hashid}
    )

    assert response["data"]["coSpeakerInvitation"] == (
        {
            "id": submission.hashid,
            "title": "Async & you",
            "speakerName": "Marco",
            "accepted": False,
        }
        if is_invited
        else None
    )


@mark.parametrize(("viewer", "is_invited"), VIEWERS)
def test_accept_co_speaker_invitation(
    graphql_client, mocker, django_capture_on_commit_callbacks, viewer, is_invited
):
    revalidate = mocker.patch("api.submissions.mutations.trigger_frontend_revalidate")
    submission, co_speaker, user = _invitation(viewer)
    initial_user = co_speaker.user
    graphql_client.force_login(user)

    with django_capture_on_commit_callbacks(execute=True):
        response = graphql_client.query(
            ACCEPT_MUTATION, variables={"submissionId": submission.hashid}
        )
    co_speaker.refresh_from_db()
    first_accepted_at = co_speaker.accepted_at

    repeated = graphql_client.query(
        ACCEPT_MUTATION, variables={"submissionId": submission.hashid}
    )
    co_speaker.refresh_from_db()

    expected = (
        {
            "__typename": "CoSpeakerInvitation",
            "id": submission.hashid,
            "accepted": True,
        }
        if is_invited
        else {"__typename": "CoSpeakerInvitationNotFound"}
    )
    assert response["data"]["acceptCoSpeakerInvitation"] == expected
    assert repeated["data"]["acceptCoSpeakerInvitation"] == expected
    assert (first_accepted_at is not None) is is_invited
    assert co_speaker.accepted_at == first_accepted_at
    assert co_speaker.user == (user if is_invited else initial_user)
    assert revalidate.call_count == (1 if is_invited else 0)
    assert submission.co_speaker_user_ids == ([user.id] if is_invited else [])


def test_co_speaker_invitation_with_an_invalid_id_is_not_found(graphql_client):
    graphql_client.force_login(UserFactory())

    query = graphql_client.query(INVITATION_QUERY, variables={"submissionId": "x"})
    mutation = graphql_client.query(ACCEPT_MUTATION, variables={"submissionId": "x"})

    assert query["data"]["coSpeakerInvitation"] is None
    assert mutation["data"]["acceptCoSpeakerInvitation"] == {
        "__typename": "CoSpeakerInvitationNotFound"
    }


def test_co_speaker_invitation_requires_login(graphql_client):
    submission = SubmissionCoSpeakerFactory().submission

    query = graphql_client.query(
        INVITATION_QUERY, variables={"submissionId": submission.hashid}
    )
    mutation = graphql_client.query(
        ACCEPT_MUTATION, variables={"submissionId": submission.hashid}
    )

    assert query["errors"][0]["message"] == "User not logged in"
    assert mutation["errors"][0]["message"] == "User not logged in"
