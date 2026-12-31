import pytest

pytestmark = pytest.mark.django_db

QUERY = """query($sessionId: ID!, $excludeTags: [ID!]!, $seen: [ID!]!) {
    nextItemToReview(
        reviewSessionId: $sessionId, excludeTags: $excludeTags, seen: $seen
    )
}"""


def _next(client, review_session, seen, exclude_tags=()):
    return client.query(
        QUERY,
        variables={
            "sessionId": review_session.id,
            "excludeTags": [str(tag.id) for tag in exclude_tags],
            "seen": [str(id) for id in seen],
        },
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

    assert _next(admin_graphql_api_client, review_session, [item.id]) is None


def test_excluded_tags_stay_out_when_skipped_items_come_back(
    admin_graphql_api_client, make_reviewer, make_item, proposals_review_session
):
    python = make_item(proposals_review_session, tags=["python"])
    web = make_item(proposals_review_session, tags=["web"])
    admin_graphql_api_client.force_login(
        make_reviewer(proposals_review_session.conference)
    )

    def next_without_web(seen):
        return _next(
            admin_graphql_api_client,
            proposals_review_session,
            seen,
            exclude_tags=web.tags.all(),
        )

    assert next_without_web([]) == str(python.id)
    assert next_without_web([python.id, web.id]) == str(python.id)
    assert next_without_web([python.id]) is None
