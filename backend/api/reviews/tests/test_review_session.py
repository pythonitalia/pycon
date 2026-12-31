import pytest

from conferences.tests.factories import ConferenceFactory
from reviews.tests.factories import AvailableScoreOptionFactory
from submissions.tests.factories import SubmissionFactory

pytestmark = pytest.mark.django_db

QUERY = """query($sessionId: ID!) {
    reviewSession(reviewSessionId: $sessionId) {
        id
        sessionType
        scoreOptions { label numericValue }
        tags { name }
    }
}"""


@pytest.mark.parametrize(
    "review_session,session_type,tags",
    [
        ("proposals", "PROPOSALS", [{"name": "python"}, {"name": "web"}]),
        ("grants", "GRANTS", []),
    ],
    indirect=["review_session"],
)
def test_review_session(
    admin_graphql_api_client,
    make_reviewer,
    review_session,
    session_type,
    tags,
):
    review_session.availablescoreoption_set.update(label="Maybe")
    AvailableScoreOptionFactory(
        review_session=review_session, numeric_value=2, label="Yes"
    )
    AvailableScoreOptionFactory(
        review_session=review_session, numeric_value=0, label="No"
    )
    SubmissionFactory(conference=review_session.conference, tags=["web", "python"])
    SubmissionFactory(conference=review_session.conference, tags=["python"])
    SubmissionFactory(conference=ConferenceFactory(), tags=["other conference"])
    admin_graphql_api_client.force_login(make_reviewer(review_session.conference))

    response = admin_graphql_api_client.query(
        QUERY, variables={"sessionId": review_session.id}
    )

    assert response["data"]["reviewSession"] == {
        "id": str(review_session.id),
        "sessionType": session_type,
        "scoreOptions": [
            {"label": "Yes", "numericValue": 2},
            {"label": "Maybe", "numericValue": 1},
            {"label": "No", "numericValue": 0},
        ],
        "tags": tags,
    }
