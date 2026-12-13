import pytest

from conferences.tests.factories import ConferenceFactory
from reviews.models import UserReview

pytestmark = pytest.mark.django_db

OPERATIONS = {
    "reviewSession": (
        "query($sessionId: ID!) { reviewSession(reviewSessionId: $sessionId) { id } }",
        lambda session_id, item_id, option_id: {"sessionId": session_id},
    ),
    "reviewItem": (
        """query($sessionId: ID!, $itemId: ID!) {
            reviewItem(reviewSessionId: $sessionId, itemId: $itemId) { id }
        }""",
        lambda session_id, item_id, option_id: {
            "sessionId": session_id,
            "itemId": item_id,
        },
    ),
    "nextItemToReview": (
        """query($sessionId: ID!) {
            nextItemToReview(reviewSessionId: $sessionId, excludeTags: [], seen: [])
        }""",
        lambda session_id, item_id, option_id: {"sessionId": session_id},
    ),
    "vote": (
        """mutation($input: VoteInput!) {
            vote(input: $input) { __typename }
        }""",
        lambda session_id, item_id, option_id: {
            "input": {
                "reviewSessionId": session_id,
                "itemId": item_id,
                "scoreOptionId": option_id,
                "comment": "",
            }
        },
    ),
}


@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize(
    "caller",
    [
        "anonymous",
        "user",
        "staff_without_permissions",
        "reviewer_of_another_conference",
    ],
)
def test_refuses_users_who_cannot_review(
    admin_graphql_api_client,
    user,
    admin_user,
    make_reviewer,
    make_item,
    review_session,
    operation,
    caller,
):
    option = review_session.availablescoreoption_set.get()
    item = make_item(review_session)

    if caller == "user":
        admin_graphql_api_client.force_login(user)
    elif caller == "staff_without_permissions":
        admin_graphql_api_client.force_login(admin_user)
    elif caller == "reviewer_of_another_conference":
        admin_graphql_api_client.force_login(make_reviewer(ConferenceFactory()))

    query, build_variables = OPERATIONS[operation]
    response = admin_graphql_api_client.query(
        query, variables=build_variables(review_session.id, item.id, option.id)
    )

    assert response["errors"][0]["message"] == "Cannot review this session"
    assert not UserReview.objects.exists()
