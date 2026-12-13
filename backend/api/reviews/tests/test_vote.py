import pytest

from conferences.tests.factories import ConferenceFactory
from reviews.models import UserReview
from reviews.tests.factories import AvailableScoreOptionFactory, UserReviewFactory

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
                "comment": "",
                **fields,
            }
        },
    )["data"]["vote"]


def _item_field(review_session):
    return "proposal" if review_session.is_proposals_review else "grant"


@pytest.mark.parametrize(
    "private_comment,saved_private_comment",
    [(None, "Secret"), ("New secret", "New secret")],
)
def test_vote_updates_the_same_vote(
    admin_graphql_api_client,
    make_reviewer,
    make_item,
    review_session,
    private_comment,
    saved_private_comment,
):
    reviewer = make_reviewer(review_session.conference)
    item = make_item(review_session)
    no = review_session.availablescoreoption_set.get()
    yes = AvailableScoreOptionFactory(review_session=review_session, numeric_value=2)
    UserReviewFactory(
        review_session=review_session,
        user=reviewer,
        score=no,
        comment="Old",
        private_comment="Secret",
        **{_item_field(review_session): item},
    )
    admin_graphql_api_client.force_login(reviewer)
    fields = {"comment": "New"}
    if private_comment is not None:
        fields["privateComment"] = private_comment

    result = _vote(admin_graphql_api_client, review_session, item, yes, **fields)

    assert result["myVote"] == {
        "scoreOptionId": str(yes.id),
        "comment": "New",
        "privateComment": saved_private_comment,
    }
    vote = UserReview.objects.get()
    assert vote.score == yes
    assert vote.private_comment == saved_private_comment


def test_no_vote_clears_the_score(
    admin_graphql_api_client, make_reviewer, make_item, review_session
):
    reviewer = make_reviewer(review_session.conference)
    item = make_item(review_session)
    UserReviewFactory(
        review_session=review_session,
        user=reviewer,
        score=review_session.availablescoreoption_set.get(),
        **{_item_field(review_session): item},
    )
    admin_graphql_api_client.force_login(reviewer)

    result = _vote(
        admin_graphql_api_client, review_session, item, None, comment="My own"
    )

    assert result["myVote"]["scoreOptionId"] is None
    assert UserReview.objects.get().score is None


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
    assert not UserReview.objects.exists()
