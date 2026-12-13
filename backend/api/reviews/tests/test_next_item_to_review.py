import pytest

from reviews.tests.factories import UserReviewFactory

pytestmark = pytest.mark.django_db

QUERY = """query($sessionId: ID!, $seen: [ID!]!) {
    nextItemToReview(reviewSessionId: $sessionId, excludeTags: [], seen: $seen)
}"""


def _next(client, review_session, seen):
    return client.query(
        QUERY,
        variables={"sessionId": review_session.id, "seen": [str(id) for id in seen]},
    )["data"]["nextItemToReview"]


def test_skipped_items_come_back_once_nothing_new_is_left(
    admin_graphql_api_client, make_reviewer, make_item, review_session
):
    reviewer = make_reviewer(review_session.conference)
    first = make_item(review_session)
    second = make_item(review_session)
    admin_graphql_api_client.force_login(reviewer)

    assert _next(admin_graphql_api_client, review_session, [first.id]) == str(second.id)
    assert _next(
        admin_graphql_api_client, review_session, [first.id, second.id]
    ) == str(first.id)


def test_nothing_left_when_everything_is_voted(
    admin_graphql_api_client, make_reviewer, make_item, review_session
):
    reviewer = make_reviewer(review_session.conference)
    item = make_item(review_session)
    item_field = "proposal" if review_session.is_proposals_review else "grant"
    UserReviewFactory(
        review_session=review_session,
        user=reviewer,
        score=review_session.availablescoreoption_set.get(),
        **{item_field: item},
    )
    admin_graphql_api_client.force_login(reviewer)

    assert _next(admin_graphql_api_client, review_session, [item.id]) is None
