import pytest

from conferences.tests.factories import ConferenceFactory
from generic_forms.models import Form, FormQuestion
from generic_forms.services import wrap_answers
from generic_forms.tests.factories import (
    FormAnswerFactory,
    FormFactory,
    FormQuestionFactory,
)
from grants.tests.factories import GrantFactory
from participants.tests.factories import ParticipantFactory
from reviews.tests.factories import AvailableScoreOptionFactory, UserReviewFactory
from submissions.tests.factories import SubmissionFactory
from users.tests.factories import UserFactory
from voting.tests.factories.ranking import RankSubmissionFactory

pytestmark = pytest.mark.django_db

QUERY = """query($sessionId: ID!, $itemId: ID!) {
    reviewItem(reviewSessionId: $sessionId, itemId: $itemId) {
        __typename
        id
        isMine
        votes { reviewerName isMine scoreLabel scoreValue comment }
        myVote { scoreOptionId comment privateComment }
        ... on ReviewProposal {
            title { en it }
            elevatorPitchHtml { en }
            tags { name }
            rankings { tag rank total }
            speaker {
                fullName
                gender
                country
                bio
                grant { status }
                proposalsCount
                otherProposals { id }
            }
        }
        ... on ReviewGrant {
            fullName
            occupation
            grantType
            needVisa
            countryType
            departureCountry
            why
            formAnswers { label value }
            hasSentProposal
            previousGrants { conference status adminUrl }
        }
    }
}"""


def _review_item(client, review_session, item):
    return client.query(
        QUERY, variables={"sessionId": review_session.id, "itemId": item.id}
    )


@pytest.mark.parametrize(
    "gender,shown_gender", [("female", "Female"), ("not_say", None)]
)
def test_review_proposal(
    admin_graphql_api_client,
    make_reviewer,
    proposals_review_session,
    gender,
    shown_gender,
):
    review_session = proposals_review_session
    conference = review_session.conference
    reviewer = make_reviewer(conference)
    speaker = UserFactory(full_name="Ada Lovelace", gender=gender, country="IT")
    proposal = SubmissionFactory(
        conference=conference,
        speaker=speaker,
        languages=["en"],
        tags=["python"],
        elevator_pitch={
            "en": "**Fast**\n<script>alert(1)</script>\n\n- one\n- two\n\nEnd",
            "it": "",
        },
    )
    other_proposal = SubmissionFactory(conference=conference, speaker=speaker)
    SubmissionFactory(conference=conference, speaker=speaker, status="cancelled")
    ParticipantFactory(conference=conference, user=speaker, bio="Hi")
    GrantFactory(conference=conference, user=speaker, status="approved")
    RankSubmissionFactory(
        submission=proposal,
        tag=proposal.tags.get(),
        rank=3,
        total_submissions_per_tag=40,
    )
    yes = AvailableScoreOptionFactory(
        review_session=review_session, numeric_value=2, label="Yes"
    )
    UserReviewFactory(
        review_session=review_session,
        proposal=proposal,
        user=UserFactory(full_name="Other Reviewer"),
        score=None,
        comment="Not my area",
    )
    UserReviewFactory(
        review_session=review_session,
        proposal=proposal,
        user=reviewer,
        score=yes,
        comment="Mine",
        private_comment="",
    )
    admin_graphql_api_client.force_login(reviewer)

    data = _review_item(admin_graphql_api_client, review_session, proposal)["data"][
        "reviewItem"
    ]

    assert data["__typename"] == "ReviewProposal"
    assert data["title"] == {"en": proposal.title.localize("en"), "it": None}
    assert data["elevatorPitchHtml"] == {
        "en": "<strong>Fast</strong><br>alert(1)<ul><li>one</li><li>two</li></ul>End"
    }
    assert data["tags"] == [{"name": "python"}]
    assert data["rankings"] == [{"tag": "python", "rank": 3, "total": 40}]
    assert data["isMine"] is False
    assert data["speaker"] == {
        "fullName": "Ada Lovelace",
        "gender": shown_gender,
        "country": "Italy",
        "bio": "Hi",
        "grant": {"status": "Approved"},
        "proposalsCount": 2,
        "otherProposals": [{"id": str(other_proposal.id)}],
    }
    assert data["votes"] == [
        {
            "reviewerName": "Other Reviewer",
            "isMine": False,
            "scoreLabel": None,
            "scoreValue": None,
            "comment": "Not my area",
        },
        {
            "reviewerName": reviewer.full_name,
            "isMine": True,
            "scoreLabel": "Yes",
            "scoreValue": 2,
            "comment": "Mine",
        },
    ]
    assert data["myVote"] == {
        "scoreOptionId": str(yes.id),
        "comment": "Mine",
        "privateComment": "",
    }


@pytest.mark.parametrize("has_form", [True, False], ids=["form", "legacy"])
def test_review_grant(
    admin_graphql_api_client, make_reviewer, grants_review_session, has_form
):
    review_session = grants_review_session
    conference = review_session.conference
    reviewer = make_reviewer(conference)
    applicant = UserFactory()
    grant = GrantFactory(
        conference=conference,
        user=applicant,
        full_name="Grace Hopper",
        occupation="student",
        grant_type=["diversity"],
        need_visa=True,
        country_type="europe",
        departure_country="FR",
        why="To learn",
    )
    if has_form:
        form = FormFactory(conference=conference, purpose=Form.Purpose.GRANT)
        why_question = FormQuestionFactory(
            form=form,
            label="Why do you need it?",
            question_type=FormQuestion.QuestionType.TEXTAREA,
            order=0,
        )
        diet_question = FormQuestionFactory(
            form=form,
            label="Diet",
            question_type=FormQuestion.QuestionType.SELECT,
            options=[{"id": "vegan", "label": "Vegan"}],
            order=1,
        )
        grant.form_answer = FormAnswerFactory(
            form=form,
            user=applicant,
            answers=wrap_answers(
                {str(why_question.pk): "My motivation", str(diet_question.pk): "vegan"}
            ),
        )
        grant.save()
    SubmissionFactory(conference=conference, speaker=applicant)
    earlier_conference = ConferenceFactory(
        name="PyCon 2024", organizer=conference.organizer
    )
    earlier_grant = GrantFactory(
        conference=earlier_conference, user=applicant, status="approved"
    )
    GrantFactory(conference=ConferenceFactory(), user=applicant)
    UserReviewFactory(
        review_session=review_session,
        grant=grant,
        user=reviewer,
        score=review_session.availablescoreoption_set.get(),
        comment="Fine",
        private_comment="Only me",
    )
    UserReviewFactory(
        review_session=review_session,
        grant=grant,
        user=UserFactory(),
        score=None,
        comment="Someone else",
    )
    admin_graphql_api_client.force_login(reviewer)

    data = _review_item(admin_graphql_api_client, review_session, grant)["data"][
        "reviewItem"
    ]

    assert data["__typename"] == "ReviewGrant"
    assert data["fullName"] == "Grace Hopper"
    assert data["occupation"] == "Student"
    assert data["grantType"] == ["Diversity"]
    assert data["needVisa"] is True
    assert data["countryType"] == "Europe"
    assert data["departureCountry"] == "France"
    assert data["why"] == "To learn"
    assert data["formAnswers"] == (
        [
            {"label": "Why do you need it?", "value": "My motivation"},
            {"label": "Diet", "value": "Vegan"},
        ]
        if has_form
        else []
    )
    assert data["hasSentProposal"] is True
    assert data["previousGrants"] == [
        {
            "conference": "PyCon 2024",
            "status": "Approved",
            "adminUrl": f"/admin/grants/grant/{earlier_grant.id}/change/",
        }
    ]
    assert data["myVote"]["privateComment"] == "Only me"
    assert [vote["comment"] for vote in data["votes"]] == ["Fine"]


def test_item_of_another_conference_is_not_found(
    admin_graphql_api_client, make_reviewer, make_item, review_session
):
    item = make_item(review_session, conference=ConferenceFactory())
    admin_graphql_api_client.force_login(make_reviewer(review_session.conference))

    response = _review_item(admin_graphql_api_client, review_session, item)

    assert not response.get("errors")
    assert response["data"]["reviewItem"] is None


def test_cancelled_proposal_is_not_found(
    admin_graphql_api_client, make_reviewer, proposals_review_session
):
    review_session = proposals_review_session
    proposal = SubmissionFactory(
        conference=review_session.conference, status="cancelled"
    )
    admin_graphql_api_client.force_login(make_reviewer(review_session.conference))

    response = _review_item(admin_graphql_api_client, review_session, proposal)

    assert response["data"]["reviewItem"] is None
