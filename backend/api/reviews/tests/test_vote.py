import pytest

from conferences.tests.factories import ConferenceFactory
from reviews import models
from reviews.tests.factories import AvailableScoreOptionFactory

pytestmark = pytest.mark.django_db

MUTATION = """mutation($input: VoteInput!) {
    vote(input: $input) {
        __typename
        ... on ReviewItem { myVote { scoreOptionId comment privateComment } }
    }
}"""


def _vote(client, review_session, item, option, **fields):
    return client.query(
        MUTATION,
        variables={
            "input": {
                "reviewSessionId": review_session.id,
                "itemId": item.id,
                "scoreOptionId": option.id if option else None,
                **fields,
            }
        },
    )["data"]["vote"]


@pytest.mark.parametrize(
    "fields,saved_comment,saved_private_comment",
    [
        ({}, "Old", "Secret"),
        ({"comment": "New"}, "New", "Secret"),
        ({"privateComment": "New secret"}, "Old", "New secret"),
        ({"comment": "", "privateComment": ""}, "", ""),
    ],
)
def test_vote_updates_the_same_vote(
    admin_graphql_api_client,
    make_reviewer,
    make_item,
    make_vote,
    review_session,
    fields,
    saved_comment,
    saved_private_comment,
):
    reviewer = make_reviewer(review_session.conference)
    item = make_item(review_session)
    no = review_session.availablescoreoption_set.get()
    yes = AvailableScoreOptionFactory(review_session=review_session, numeric_value=2)
    make_vote(
        review_session,
        item,
        user=reviewer,
        score=no,
        comment="Old",
        private_comment="Secret",
    )
    admin_graphql_api_client.force_login(reviewer)

    result = _vote(admin_graphql_api_client, review_session, item, yes, **fields)

    assert result["myVote"] == {
        "scoreOptionId": str(yes.id),
        "comment": saved_comment,
        "privateComment": saved_private_comment,
    }
    vote = models.UserReview.objects.get()
    assert vote.score == yes
    assert vote.comment == saved_comment
    assert vote.private_comment == saved_private_comment


def test_no_vote_clears_the_score(
    admin_graphql_api_client, make_reviewer, make_item, make_vote, review_session
):
    reviewer = make_reviewer(review_session.conference)
    item = make_item(review_session)
    make_vote(
        review_session,
        item,
        user=reviewer,
        score=review_session.availablescoreoption_set.get(),
    )
    admin_graphql_api_client.force_login(reviewer)

    result = _vote(
        admin_graphql_api_client, review_session, item, None, comment="My own"
    )

    assert result["myVote"]["scoreOptionId"] is None
    assert models.UserReview.objects.get().score is None


@pytest.mark.parametrize(
    "case", ["option_of_another_session", "item_of_another_conference"]
)
def test_vote_not_found(
    admin_graphql_api_client, make_reviewer, make_item, review_session, case
):
    option = review_session.availablescoreoption_set.get()
    item = make_item(review_session)
    if case == "option_of_another_session":
        option = AvailableScoreOptionFactory()
    else:
        item = make_item(review_session, conference=ConferenceFactory())
    admin_graphql_api_client.force_login(make_reviewer(review_session.conference))

    result = _vote(admin_graphql_api_client, review_session, item, option)

    assert result["__typename"] == "NotFound"
    assert not models.UserReview.objects.exists()


@pytest.mark.parametrize("status", ["draft", "completed"])
@pytest.mark.parametrize(
    "review_session,can_vote",
    [("grants", False), ("proposals", True)],
    indirect=["review_session"],
)
def test_vote_when_session_is_not_reviewing(
    admin_graphql_api_client,
    make_reviewer,
    make_item,
    review_session,
    status,
    can_vote,
):
    review_session.status = status
    review_session.save()
    item = make_item(review_session)
    option = review_session.availablescoreoption_set.get()
    admin_graphql_api_client.force_login(make_reviewer(review_session.conference))

    response = admin_graphql_api_client.query(
        MUTATION,
        variables={
            "input": {
                "reviewSessionId": review_session.id,
                "itemId": item.id,
                "scoreOptionId": option.id,
            }
        },
    )

    errors = [error["message"] for error in response.get("errors", [])]
    assert errors == ([] if can_vote else ["Voting is closed for this session"])
    assert models.UserReview.objects.exists() is can_vote
