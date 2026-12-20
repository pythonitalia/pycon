import pytest
from django.contrib.admin.models import LogEntry

from conferences.tests.factories import ConferenceFactory
from grants.models import Grant
from grants.tests.factories import GrantFactory
from notifications.models import EmailTemplateIdentifier
from notifications.tests.factories import EmailTemplateFactory
from participants.models import Participant
from generic_forms.models import Form, FormAnswer, FormQuestion
from generic_forms.tests.factories import FormFactory, FormQuestionFactory
from privacy_policy.models import PrivacyPolicyAcceptanceRecord

pytestmark = pytest.mark.django_db


# the soft questions that move into the generic form; gender and
# occupation stay structured (grants summary aggregates their columns)
SOFT_FIELD_KEYS = [
    "ageGroup",
    "pythonUsage",
    "communityContribution",
    "beenToOtherEvents",
    "why",
    "notes",
]


def _grant_form(conference):
    form = FormFactory(conference=conference, purpose=Form.Purpose.GRANT)
    why = FormQuestionFactory(
        form=form,
        label="Why do you need a grant?",
        question_type=FormQuestion.QuestionType.TEXTAREA,
        required=True,
    )
    diet = FormQuestionFactory(
        form=form,
        label="Diet",
        question_type=FormQuestion.QuestionType.SELECT,
        options=[
            {"id": "vegan", "label": "Vegan"},
            {"id": "veggie", "label": "Veggie"},
        ],
    )
    return form, why, diet


def _send_grant(client, conference, conference_code=None, exclude=None, **kwargs):
    grant = GrantFactory.build(conference=conference)
    document = """
        mutation SendGrant($input: SendGrantInput!) {
            sendGrant(input: $input) {
                __typename

                ... on Grant {
                    id
                }

                ... on GrantErrors {
                    errors {
                        validationConference: conference
                        validationName: name
                        validationFullName: fullName
                        validationGender: gender
                        validationGrantType: grantType
                        validationOccupation: occupation
                        validationAgeGroup: ageGroup
                        validationPythonUsage: pythonUsage
                        validationCommunityContribution: communityContribution
                        validationBeenToOtherEvents: beenToOtherEvents
                        validationNeedsFundsForTravel: needsFundsForTravel
                        validationNeedVisa: needVisa
                        validationNeedAccommodation: needAccommodation
                        validationWhy: why
                        validationNotes: notes
                        validationDepartureCountry: departureCountry
                        validationNationality: nationality
                        validationDepartureCity: departureCity
                        validationParticipantBio: participantBio
                        validationParticipantWebsite: participantWebsite
                        validationParticipantTwitterHandle: participantTwitterHandle
                        validationparticipantInstagramHandle: participantInstagramHandle
                        validationParticipantLinkedinUrl: participantLinkedinUrl
                        validationParticipantFacebookUrl: participantFacebookUrl
                        validationParticipantMastodonHandle: participantMastodonHandle
                        nonFieldErrors
                        answersErrors
                    }
                }
            }
        }
    """

    defaults = {
        "name": grant.name,
        "fullName": grant.full_name,
        "conference": conference_code or conference.code,
        "ageGroup": grant.age_group,
        "gender": grant.gender,
        "occupation": grant.occupation,
        "grantType": grant.grant_type,
        "pythonUsage": grant.python_usage,
        "communityContribution": grant.community_contribution,
        "beenToOtherEvents": grant.been_to_other_events,
        "needsFundsForTravel": grant.needs_funds_for_travel,
        "needVisa": grant.need_visa,
        "needAccommodation": grant.need_accommodation,
        "why": grant.why,
        "notes": grant.notes,
        "departureCountry": grant.departure_country,
        "nationality": grant.nationality,
        "departureCity": grant.departure_city,
        "participantBio": "my bio",
        "participantWebsite": "http://website.it",
        "participantTwitterHandle": "handle",
        "participantInstagramHandle": "handleinsta",
        "participantLinkedinUrl": "https://linkedin.com/fake-link",
        "participantFacebookUrl": "https://facebook.com/fake-link",
        "participantMastodonHandle": "fake@mastodon.social",
    }

    variables = {**defaults, **kwargs}
    for key in exclude or []:
        variables.pop(key, None)

    response = client.query(document, variables={"input": variables})

    return response


def test_send_grant(
    graphql_client, user, mocker, django_capture_on_commit_callbacks, sent_emails
):
    mocker.patch("notifications.tasks.send_pending_email.delay")
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )

    with django_capture_on_commit_callbacks(execute=True):
        response = _send_grant(graphql_client, conference)

    # The API response is successful
    assert response["data"]["sendGrant"]["__typename"] == "Grant"
    assert response["data"]["sendGrant"]["id"]

    # A participant is created
    participant = Participant.objects.get(conference=conference, user_id=user.id)
    assert participant.bio == "my bio"

    # A grant object is created
    grant = Grant.objects.get(id=response["data"]["sendGrant"]["id"])
    assert grant.conference == conference
    assert PrivacyPolicyAcceptanceRecord.objects.filter(
        user=user, conference=conference, privacy_policy="grant"
    ).exists()

    # Verify a log entry is created for the grant creation
    assert LogEntry.objects.count() == 1
    log_entry = LogEntry.objects.first()
    assert log_entry.user_id == user.id
    assert log_entry.user == user
    assert log_entry.object_id == str(grant.id)
    assert log_entry.change_message == "Grant created."

    # Verify that the correct email template was used and email was sent
    emails_sent = sent_emails()
    assert emails_sent.count() == 1

    sent_email = emails_sent.first()
    assert (
        sent_email.email_template.identifier
        == EmailTemplateIdentifier.grant_application_confirmation
    )
    assert sent_email.email_template.conference == conference
    assert sent_email.recipient == user
    assert sent_email.recipient_email == user.email

    # Verify placeholders were processed correctly
    assert sent_email.placeholders["user_name"] == user.full_name


def test_cannot_send_a_grant_if_grants_are_closed(graphql_client, user, mocker):
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=False)

    response = _send_grant(graphql_client, conference)

    assert not response.get("errors")
    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["nonFieldErrors"] == [
        "The grants form is not open!"
    ]


def test_cannot_send_a_grant_if_grants_deadline_do_not_exists(graphql_client, user):
    conference = ConferenceFactory()
    assert list(conference.deadlines.all()) == []
    graphql_client.force_login(user)

    response = _send_grant(graphql_client, conference)

    assert not response.get("errors")
    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["nonFieldErrors"] == [
        "The grants form is not open!"
    ]


def test_cannot_send_a_grant_as_unlogged_user(graphql_client):
    conference = ConferenceFactory()

    resp = _send_grant(graphql_client, conference)

    assert resp["errors"][0]["message"] == "User not logged in"


def test_cannot_send_two_grants_to_the_same_conference(graphql_client, user, mocker):
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )
    _send_grant(graphql_client, conference)

    response = _send_grant(graphql_client, conference)

    assert not response.get("errors")
    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["nonFieldErrors"] == [
        "Grant already submitted!"
    ]


def test_can_send_two_grants_to_different_conferences(
    graphql_client, user, mocker, django_capture_on_commit_callbacks
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)
    conference_2 = ConferenceFactory(active_grants=True)
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )
    EmailTemplateFactory(
        conference=conference_2,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )
    first_response = _send_grant(graphql_client, conference)
    assert not first_response.get("errors")
    assert first_response["data"]["sendGrant"]["__typename"] == "Grant"

    second_response = _send_grant(graphql_client, conference_2)

    assert not second_response.get("errors")
    assert second_response["data"]["sendGrant"]["__typename"] == "Grant"


def test_invalid_conference(graphql_client, user):
    graphql_client.force_login(user)

    response = _send_grant(
        graphql_client, ConferenceFactory(), conference_code="invalid"
    )

    assert not response.get("errors")
    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["validationConference"] == [
        "Invalid conference"
    ]


def test_cannot_send_grant_outside_allowed_values(
    graphql_client,
    user,
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(
        active_grants=True,
    )

    response = _send_grant(
        graphql_client,
        conference,
        name="Marcotte" * 50,
        departureCountry="Very long location" * 50,
        nationality="Freedonia" * 50,
        departureCity="Emerald City " * 50,
        why="Very long why" * 100,
        pythonUsage="Very long python usage" * 100,
        beenToOtherEvents="Very long been to other events" * 100,
        communityContribution="Very long community contribution" * 100,
        notes="Very long notes" * 100,
    )

    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["validationName"] == [
        "name: Cannot be more than 300 chars"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationDepartureCountry"] == [
        "departure_country: Cannot be more than 100 chars"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationNationality"] == [
        "nationality: Cannot be more than 100 chars"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationDepartureCity"] == [
        "departure_city: Cannot be more than 100 chars"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationWhy"] == [
        "why: Cannot be more than 1000 chars"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationPythonUsage"] == [
        "python_usage: Cannot be more than 700 chars"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationBeenToOtherEvents"] == [
        "been_to_other_events: Cannot be more than 500 chars"
    ]
    assert response["data"]["sendGrant"]["errors"][
        "validationCommunityContribution"
    ] == ["community_contribution: Cannot be more than 900 chars"]
    assert response["data"]["sendGrant"]["errors"]["validationNotes"] == [
        "notes: Cannot be more than 350 chars"
    ]


def test_cannot_send_grant_with_empty_values(
    graphql_client,
    user,
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(
        active_grants=True,
    )

    response = _send_grant(
        graphql_client,
        conference,
        fullName="",
        pythonUsage="",
        beenToOtherEvents="",
        why="",
    )

    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["validationFullName"] == [
        "full_name: Cannot be empty"
    ]


def test_cannot_send_grant_with_empty_values_if_needs_funds_for_travel(
    graphql_client,
    user,
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(
        active_grants=True,
    )

    response = _send_grant(
        graphql_client,
        conference,
        needsFundsForTravel=True,
        departureCountry="",
        departureCity="",
        nationality="",
    )

    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["validationDepartureCountry"] == [
        "departure_country: Cannot be empty"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationDepartureCity"] == [
        "departure_city: Cannot be empty"
    ]
    assert response["data"]["sendGrant"]["errors"]["validationNationality"] == [
        "nationality: Cannot be empty"
    ]


def test_submit_grant_with_existing_participant(graphql_client, user):
    graphql_client.force_login(user)
    conference = ConferenceFactory(
        active_grants=True,
    )
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )
    participant = Participant.objects.create(
        conference=conference, user_id=user.id, bio="old bio"
    )

    response = _send_grant(
        graphql_client,
        conference,
        participantBio="my bio",
        participantWebsite="https://sushi.com",
    )

    assert response["data"]["sendGrant"]["__typename"] == "Grant"
    assert response["data"]["sendGrant"]["id"]

    grant = Grant.objects.get(id=response["data"]["sendGrant"]["id"])
    assert grant.status == Grant.Status.pending
    assert grant.conference == conference
    assert grant.user_id == user.id

    participant.refresh_from_db()
    assert participant.bio == "my bio"
    assert participant.website == "https://sushi.com"


def test_send_grant_with_answers_and_no_legacy_soft_fields(
    graphql_client, user, django_capture_on_commit_callbacks, sent_emails
):
    """The exact post-cutover frontend payload: answers map, no soft fields."""
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )
    form, why, diet = _grant_form(conference)

    with django_capture_on_commit_callbacks(execute=True):
        response = _send_grant(
            graphql_client,
            conference,
            exclude=SOFT_FIELD_KEYS,
            gender="male",
            occupation="developer",
            answers={str(why.pk): "I need support to attend", str(diet.pk): "vegan"},
        )

    assert response["data"]["sendGrant"]["__typename"] == "Grant"
    grant = Grant.objects.get(id=response["data"]["sendGrant"]["id"])
    assert grant.form_answer is not None
    assert grant.form_answer.form == form
    assert grant.form_answer.user_id == user.id
    assert grant.form_answer.answers == {
        "version": 1,
        "answers": {str(why.pk): "I need support to attend", str(diet.pk): "vegan"},
    }
    assert grant.why == ""
    assert grant.python_usage == ""
    # gender/occupation stay structured: the grants summary aggregates them
    assert grant.gender == "male"
    assert grant.occupation == "developer"


def test_send_grant_with_answers_tolerates_omitted_gender_and_occupation(
    graphql_client, user, django_capture_on_commit_callbacks, sent_emails
):
    """Defensive: NOT NULL columns must never see None from a sparse payload."""
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)
    EmailTemplateFactory(
        conference=conference,
        identifier=EmailTemplateIdentifier.grant_application_confirmation,
    )
    _form, why, _diet = _grant_form(conference)

    with django_capture_on_commit_callbacks(execute=True):
        response = _send_grant(
            graphql_client,
            conference,
            exclude=SOFT_FIELD_KEYS + ["gender", "occupation"],
            answers={str(why.pk): "I need support to attend"},
        )

    assert response["data"]["sendGrant"]["__typename"] == "Grant"
    grant = Grant.objects.get(id=response["data"]["sendGrant"]["id"])
    assert grant.gender == ""
    assert grant.occupation == ""


def test_send_grant_with_invalid_answers_returns_per_question_errors(
    graphql_client, user
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)
    _form, why, diet = _grant_form(conference)

    response = _send_grant(
        graphql_client,
        conference,
        exclude=SOFT_FIELD_KEYS,
        answers={str(diet.pk): "carnivore"},
    )

    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["answersErrors"] == {
        str(why.pk): ["This question is required."],
        str(diet.pk): ["Invalid option."],
    }
    assert Grant.objects.count() == 0
    assert FormAnswer.objects.count() == 0


def test_send_grant_with_answers_but_no_form_configured_is_rejected(
    graphql_client, user
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(active_grants=True)

    response = _send_grant(
        graphql_client,
        conference,
        exclude=SOFT_FIELD_KEYS,
        answers={"1": "hello"},
    )

    assert response["data"]["sendGrant"]["__typename"] == "GrantErrors"
    assert response["data"]["sendGrant"]["errors"]["nonFieldErrors"] == [
        "The grants form is not configured for this conference"
    ]
    assert Grant.objects.count() == 0
    assert FormAnswer.objects.count() == 0
