from i18n.strings import LazyI18nString
import pytest
from uuid import uuid4
from users.tests.factories import UserFactory
from conferences.tests.factories import ConferenceFactory
from submissions.tests.factories import (
    ProposalMaterialFactory,
    SubmissionCoSpeakerFactory,
    SubmissionFactory,
    SubmissionTagFactory,
)
from files_upload.tests.factories import (
    FileFactory,
    ParticipantAvatarFileFactory,
    ProposalMaterialFileFactory,
)
from pytest import mark

from participants.models import Participant
from submissions.models import ProposalMaterial, Submission

pytestmark = mark.django_db


def _update_submission(
    graphql_client,
    *,
    submission,
    new_topic=None,
    new_audience=None,
    new_type=None,
    new_tag=None,
    new_duration=None,
    new_title=None,
    new_elevator_pitch=None,
    new_abstract=None,
    new_previous_talk_video="",
    new_speaker_level=Submission.SPEAKER_LEVELS.new,
    new_languages=["en"],
    new_short_social_summary="",
    new_speaker_bio="",
    new_speaker_photo=None,
    new_speaker_website="",
    new_speaker_twitter_handle="",
    new_instagram_handle="",
    new_speaker_linkedin_url="",
    new_speaker_facebook_url="",
    new_speaker_mastodon_handle="",
    new_speaker_availabilities=None,
    new_materials=None,
    new_do_not_record=None,
    new_co_speaker_emails=None,
    omit_tags=False,
):
    new_topic = new_topic or submission.topic
    new_audience = new_audience or submission.audience_level
    new_type = new_type or submission.type
    new_tag = new_tag or submission.tags.first()
    new_duration = new_duration or submission.duration
    new_title = new_title or {"en": "new title to use"}
    new_elevator_pitch = new_elevator_pitch or {"en": "This is an elevator pitch"}
    new_abstract = new_abstract or {"en": "abstract here"}
    short_social_summary = new_short_social_summary or ""
    new_speaker_photo = new_speaker_photo or FileFactory().id
    new_speaker_availabilities = new_speaker_availabilities or {}
    new_materials = new_materials or []
    new_do_not_record = new_do_not_record or submission.do_not_record

    return graphql_client.query(
        """
    mutation Submission($input: UpdateSubmissionInput!) {
        updateSubmission(input: $input) {
            __typename

            ... on Submission {
                id
                title(language: "en")
                notes
                abstract(language: "en")
                elevatorPitch(language: "en")
                shortSocialSummary

                topic {
                    name
                    id
                }

                audienceLevel {
                    id
                    name
                }

                languages {
                    code
                }

                type {
                    id
                    name
                }

                tags {
                    name
                    id
                }

                conference {
                    id
                    name
                }

                duration {
                    id
                    name
                }

                speakerLevel
                previousTalkVideo
                doNotRecord
            }

            ... on SendSubmissionErrors {
                errors {
                    nonFieldErrors
                    validationTitle: title
                    validationNotes: notes
                    validationTopic: topic
                    validationAbstract: abstract
                    validationElevatorPitch: elevatorPitch
                    validationDuration: duration
                    validationAudienceLevel: audienceLevel
                    validationType: type
                    validationLanguages: languages
                    validationPreviousTalkVideo: previousTalkVideo
                    validationPreviousSpeakerLevel: speakerLevel
                    validationSpeakerBio: speakerBio
                    validationSpeakerPhoto: speakerPhoto
                    validationSpeakerWebsite: speakerWebsite
                    validationSpeakerTwitterHandle: speakerTwitterHandle
                    validationSpeakerInstagramHandle: speakerInstagramHandle
                    validationSpeakerLinkedinUrl: speakerLinkedinUrl
                    validationSpeakerFacebookUrl: speakerFacebookUrl
                    validationMaterials: materials {
                        fileId
                        url
                        id
                    }
                    validationCoSpeakerEmails: coSpeakerEmails
                }
            }
        }
    }
    """,
        variables={
            "input": {
                "instance": submission.hashid,
                "title": new_title,
                "elevatorPitch": new_elevator_pitch,
                "abstract": new_abstract,
                "topic": new_topic.id,
                "audienceLevel": new_audience.id,
                "type": new_type.id,
                "languages": new_languages,
                "notes": "notes here",
                **({} if omit_tags else {"tags": [new_tag.id]}),
                "duration": new_duration.id,
                "speakerLevel": new_speaker_level,
                "previousTalkVideo": new_previous_talk_video,
                "shortSocialSummary": short_social_summary,
                "speakerBio": new_speaker_bio,
                "speakerPhoto": new_speaker_photo,
                "speakerWebsite": new_speaker_website,
                "speakerTwitterHandle": new_speaker_twitter_handle,
                "speakerInstagramHandle": new_instagram_handle,
                "speakerLinkedinUrl": new_speaker_linkedin_url,
                "speakerFacebookUrl": new_speaker_facebook_url,
                "speakerMastodonHandle": new_speaker_mastodon_handle,
                "speakerAvailabilities": new_speaker_availabilities,
                "materials": new_materials,
                "doNotRecord": new_do_not_record,
                **(
                    {}
                    if new_co_speaker_emails is None
                    else {"coSpeakerEmails": new_co_speaker_emails}
                ),
            }
        },
    )


def test_update_submission(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_previous_talk_video="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        new_short_social_summary="test",
        new_speaker_facebook_url="http://facebook.com/pythonpizza",
        new_speaker_linkedin_url="http://linkedin.com/company/pythonpizza",
    )

    submission.refresh_from_db()

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"

    participant = Participant.objects.first()
    assert participant.facebook_url == "http://facebook.com/pythonpizza"
    assert participant.linkedin_url == "http://linkedin.com/company/pythonpizza"


def test_update_submission_without_tags_keeps_existing_tags(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life",),
        languages=("en",),
        durations=("10",),
        active_cfp=True,
        audience_levels=("adult",),
        submission_types=("talk",),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
    )

    graphql_client.force_login(user)

    response = _update_submission(graphql_client, submission=submission, omit_tags=True)

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    assert {tag.name for tag in submission.tags.all()} == {"python", "ml"}


@pytest.mark.parametrize(
    ("new_co_speaker_emails", "expected_emails", "expected_notified_emails"),
    [
        (None, ["kept@example.org", "removed@example.org"], []),
        (
            ["Kept@example.org", "Added@example.org"],
            ["kept@example.org", "Added@example.org"],
            ["Added@example.org"],
        ),
    ],
)
def test_update_submission_co_speakers(
    graphql_client,
    user,
    mocker,
    django_capture_on_commit_callbacks,
    new_co_speaker_emails,
    expected_emails,
    expected_notified_emails,
):
    mock_email = mocker.patch("api.submissions.mutations.send_co_speaker_added_email")
    conference = ConferenceFactory(
        topics=("life",),
        languages=("en",),
        durations=("10",),
        active_cfp=True,
        audience_levels=("adult",),
        submission_types=("talk",),
    )
    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        conference=conference,
    )
    SubmissionCoSpeakerFactory(
        submission=submission, user=None, email="kept@example.org"
    )
    SubmissionCoSpeakerFactory(
        submission=submission, user=None, email="removed@example.org"
    )

    graphql_client.force_login(user)

    with django_capture_on_commit_callbacks(execute=True):
        response = _update_submission(
            graphql_client,
            submission=submission,
            new_co_speaker_emails=new_co_speaker_emails,
            omit_tags=True,
        )

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    assert list(submission.co_speakers.values_list("email", flat=True)) == (
        expected_emails
    )
    notified_emails = [
        submission.co_speakers.get(id=call.kwargs["co_speaker_id"]).email
        for call in mock_email.delay.call_args_list
    ]
    assert notified_emails == expected_notified_emails


@pytest.mark.parametrize("already_invited", [True, False])
def test_update_submission_readding_removed_co_speaker(
    graphql_client,
    user,
    mocker,
    django_capture_on_commit_callbacks,
    already_invited,
):
    mock_email = mocker.patch("api.submissions.mutations.send_co_speaker_added_email")
    conference = ConferenceFactory(
        topics=("life",),
        languages=("en",),
        durations=("10",),
        active_cfp=True,
        audience_levels=("adult",),
        submission_types=("talk",),
    )
    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        conference=conference,
    )
    co_speaker = SubmissionCoSpeakerFactory(
        submission=submission,
        email="ester@example.org",
        invited=already_invited,
        accepted=True,
    )

    graphql_client.force_login(user)

    with django_capture_on_commit_callbacks(execute=True):
        _update_submission(
            graphql_client,
            submission=submission,
            new_co_speaker_emails=[],
            omit_tags=True,
        )

    co_speaker.refresh_from_db()
    assert co_speaker.removed_at is not None
    assert co_speaker.accepted_at is None
    assert list(submission.co_speakers.all()) == []

    with django_capture_on_commit_callbacks(execute=True):
        response = _update_submission(
            graphql_client,
            submission=submission,
            new_co_speaker_emails=["Ester@example.org"],
            omit_tags=True,
        )

    co_speaker.refresh_from_db()
    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    assert co_speaker.removed_at is None
    assert co_speaker.accepted_at is None
    assert list(submission.co_speakers.values_list("id", flat=True)) == [co_speaker.id]
    assert mock_email.delay.call_count == (0 if already_invited else 1)


def test_update_submission_failure_keeps_co_speakers(graphql_client, user, mocker):
    mocker.patch.object(
        Participant.objects, "update_or_create", side_effect=RuntimeError
    )
    conference = ConferenceFactory(
        topics=("life",),
        languages=("en",),
        durations=("10",),
        active_cfp=True,
        audience_levels=("adult",),
        submission_types=("talk",),
    )
    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        conference=conference,
    )
    SubmissionCoSpeakerFactory(
        submission=submission, user=None, email="kept@example.org"
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_co_speaker_emails=["added@example.org"],
        omit_tags=True,
    )

    assert response["errors"]
    assert list(submission.co_speakers.values_list("email", flat=True)) == [
        "kept@example.org"
    ]


@pytest.mark.parametrize(
    ("status", "new_co_speaker_emails", "is_allowed", "expected_emails"),
    [
        (Submission.STATUS.proposed, ["Kept@example.org"], True, ["kept@example.org"]),
        (Submission.STATUS.proposed, None, True, ["kept@example.org"]),
        (
            Submission.STATUS.proposed,
            ["kept@example.org", "added@example.org"],
            False,
            ["kept@example.org"],
        ),
        (Submission.STATUS.proposed, [], False, ["kept@example.org"]),
        (
            Submission.STATUS.accepted,
            ["kept@example.org", "added@example.org"],
            True,
            ["kept@example.org", "added@example.org"],
        ),
    ],
)
def test_update_submission_co_speakers_after_cfp_deadline(
    graphql_client, user, status, new_co_speaker_emails, is_allowed, expected_emails
):
    conference = ConferenceFactory(
        topics=("life",),
        languages=("en",),
        durations=("10",),
        active_cfp=False,
        audience_levels=("adult",),
        submission_types=("talk",),
    )
    submission = SubmissionFactory(
        speaker_id=user.id,
        status=status,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        conference=conference,
    )
    SubmissionCoSpeakerFactory(
        submission=submission, user=None, email="kept@example.org"
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_title=submission.title.data,
        new_abstract=submission.abstract.data,
        new_elevator_pitch=submission.elevator_pitch.data,
        new_co_speaker_emails=new_co_speaker_emails,
        omit_tags=True,
    )

    update = response["data"]["updateSubmission"]
    if is_allowed:
        assert update["__typename"] == "Submission"
    else:
        assert update["errors"]["validationCoSpeakerEmails"] == [
            "You cannot edit the co-speakers after the call for proposals deadline has passed."
        ]
    assert (
        list(submission.co_speakers.values_list("email", flat=True)) == expected_emails
    )


def test_update_submission_with_materials(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_file = ProposalMaterialFileFactory(uploaded_by=user)
    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": new_file.id,
                "url": "",
                "name": "test.pdf",
            },
            {
                "fileId": None,
                "url": "https://www.google.com",
                "name": "https://www.google.com",
            },
        ],
    )

    submission.refresh_from_db()
    materials = submission.materials.order_by("id").all()

    assert len(materials) == 2
    assert materials[0].file_id == new_file.id
    assert materials[0].url == ""
    assert materials[0].name == "test.pdf"

    assert materials[1].file_id is None
    assert materials[1].url == "https://www.google.com"
    assert materials[1].name == "https://www.google.com"

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"


def test_update_submission_with_existing_materials(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )
    existing_material = ProposalMaterialFactory(
        proposal=submission, file=ProposalMaterialFileFactory(uploaded_by=user)
    )
    to_delete_material = ProposalMaterialFactory(
        proposal=submission, file=None, url="https://www.google.com"
    )

    graphql_client.force_login(user)

    new_file = ProposalMaterialFileFactory(uploaded_by=user)
    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": new_file.id,
                "url": "",
                "name": "test.pdf",
            },
            {
                "id": existing_material.id,
                "fileId": None,
                "url": "https://www.google.com",
                "name": "https://www.google.com",
            },
        ],
    )

    submission.refresh_from_db()
    materials = submission.materials.order_by("id").all()

    assert len(materials) == 2

    existing_material.refresh_from_db()

    assert existing_material.file_id is None
    assert existing_material.url == "https://www.google.com"
    assert existing_material.name == "https://www.google.com"

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"

    assert not ProposalMaterial.objects.filter(id=to_delete_material.id).exists()


def test_update_submission_with_invalid_url(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": None,
                "url": "invalid-url",
                "name": "test.pdf",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "url"
    ] == ["Invalid URL"]


def test_update_submission_with_other_submission_material(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )
    other_submission_material = ProposalMaterialFactory(
        proposal=SubmissionFactory(conference=conference),
        file=ProposalMaterialFileFactory(uploaded_by=user),
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "id": other_submission_material.id,
                "fileId": None,
                "url": "https://www.google.com",
                "name": "https://www.google.com",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "id"
    ] == ["Material not found"]


def test_update_submission_with_invalid_material_id(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "id": "invalid-id",
                "fileId": None,
                "url": "https://www.google.com",
                "name": "https://www.google.com",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "id"
    ] == ["Invalid material id"]


def test_update_submission_with_nonexistent_file_id(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": uuid4(),
                "url": "",
                "name": "name",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "fileId"
    ] == ["File not found"]


def test_update_submission_with_file_from_different_user(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": ProposalMaterialFileFactory(uploaded_by=UserFactory()).id,
                "url": "",
                "name": "name",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "fileId"
    ] == ["File not found"]


def test_update_submission_with_wrong_file_type(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": ParticipantAvatarFileFactory(uploaded_by=user).id,
                "url": "",
                "name": "name",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "fileId"
    ] == ["File not found"]


def test_update_submission_with_too_long_url(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": None,
                "url": f"https://www.googl{'e' * 2049}.com",
                "name": "name",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "url"
    ] == ["URL is too long"]


@pytest.mark.parametrize(
    "url",
    [
        "ftp://www.google.com",
        "//www.google.com",
        "google.com/test",
        "no/url",
    ],
)
def test_update_submission_with_invalid_urls(graphql_client, user, url):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": None,
                "url": url,
                "name": "name",
            },
        ],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationMaterials"][0][
        "url"
    ] == ["Invalid URL"]


def test_update_submission_with_too_many_materials(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_materials=[
            {
                "fileId": None,
                "url": "https://www.google.com",
                "name": "test.pdf",
            },
        ]
        * 4,
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["nonFieldErrors"] == [
        "You can only add up to 3 materials"
    ]


def test_update_submission_speaker_availabilities(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_speaker_availabilities={
            "2023-12-10@am": "unavailable",
            "2023-12-11@pm": "unavailable",
            "2023-12-12@am": "preferred",
            "2023-12-13@am": None,
        },
    )

    submission.refresh_from_db()

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"

    participant = Participant.objects.first()
    assert participant.speaker_availabilities == {
        "2023-12-10@am": "unavailable",
        "2023-12-11@pm": "unavailable",
        "2023-12-12@am": "preferred",
        "2023-12-13@am": None,
    }


def test_update_submission_with_invalid_facebook_social_url(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_previous_talk_video="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        new_short_social_summary="test",
        new_speaker_facebook_url="http://google.com/something-else",
    )

    submission.refresh_from_db()

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"][
        "validationSpeakerFacebookUrl"
    ] == ["Facebook URL should be a facebook.com link"]


def test_update_submission_with_invalid_linkedin_social_url(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_previous_talk_video="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        new_short_social_summary="test",
        new_speaker_linkedin_url="http://google.com/something-else",
    )

    submission.refresh_from_db()

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"][
        "validationSpeakerLinkedinUrl"
    ] == ["Linkedin URL should be a linkedin.com link"]


def test_update_submission_with_photo_to_upload(
    graphql_client,
    user,
):
    file = FileFactory()

    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_previous_talk_video="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        new_short_social_summary="test",
        new_speaker_photo=file.id,
    )

    submission.refresh_from_db()

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    participant = Participant.objects.get(conference=conference, user_id=user.id)
    assert participant.photo_file_id == file.id


def test_cannot_update_submission_with_lang_outside_allowed_values(
    graphql_client, user
):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en",),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
    )

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_languages=["it"],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"

    assert response["data"]["updateSubmission"]["errors"]["validationLanguages"] == [
        "Language (it) is not allowed"
    ]


def test_can_edit_submission_outside_cfp(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en", "it"),
        durations=("10", "20"),
        active_cfp=False,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
    )

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_languages=["en"],
        new_title=submission.title.data,  # Keep title unchanged
        new_abstract=submission.abstract.data,  # Keep abstract unchanged
        new_elevator_pitch=submission.elevator_pitch.data,  # Keep elevator pitch unchanged
    )

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    submission = Submission.objects.get(id=submission.id)
    assert list(submission.languages.values_list("code", flat=True)) == ["en"]


def test_cannot_edit_submission_if_not_the_owner(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en",),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
    )

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_languages=["en"],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"

    assert response["data"]["updateSubmission"]["errors"]["nonFieldErrors"] == [
        "You cannot edit this submission"
    ]


def test_make_submission_multi_lingual(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en", "it"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_title={
            "en": "English",
            "it": "Italian",
        },
        new_elevator_pitch={
            "en": "Elevator English",
            "it": "Elevator Italian",
        },
        new_abstract={
            "en": "Abstract English",
            "it": "Abstract Italian",
        },
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_previous_talk_video="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        new_languages=["en", "it"],
    )

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"

    submission.refresh_from_db()

    assert submission.title.localize("en") == "English"
    assert submission.title.localize("it") == "Italian"

    assert submission.elevator_pitch.localize("en") == "Elevator English"
    assert submission.elevator_pitch.localize("it") == "Elevator Italian"

    assert submission.abstract.localize("en") == "Abstract English"
    assert submission.abstract.localize("it") == "Abstract Italian"


def test_edit_submission_multi_lingual_fields_required(graphql_client, user):
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en", "it"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
    )

    graphql_client.force_login(user)

    new_topic = conference.topics.filter(name="diy").first()
    new_audience = conference.audience_levels.filter(name="senior").first()
    new_tag = SubmissionTagFactory(name="yello")
    new_duration = conference.durations.filter(name="20m").first()
    new_type = conference.submission_types.filter(name="workshop").first()

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_title={
            "en": "English",
            "it": "",
        },
        new_elevator_pitch={
            "en": "Elevator English",
            "it": "",
        },
        new_abstract={
            "en": "Abstract English",
            "it": "",
        },
        new_topic=new_topic,
        new_audience=new_audience,
        new_tag=new_tag,
        new_duration=new_duration,
        new_type=new_type,
        new_speaker_level=Submission.SPEAKER_LEVELS.experienced,
        new_previous_talk_video="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        new_languages=["en", "it"],
    )

    submission.refresh_from_db()

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationAbstract"] == [
        "Italian: Cannot be empty"
    ]
    assert response["data"]["updateSubmission"]["errors"]["validationTitle"] == [
        "Italian: Cannot be empty"
    ]

    assert submission.languages.count() == 1


def test_update_submission_with_do_not_record_true(graphql_client, user):
    graphql_client.force_login(user)

    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("it", "en"),
        durations=("10", "20"),
        active_cfp=True,
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["it"],
        tags=["python", "ml"],
        conference=conference,
        speaker_level=Submission.SPEAKER_LEVELS.intermediate,
        previous_talk_video="https://www.youtube.com/watch?v=SlPhMPnQ58k",
        do_not_record=False,
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_do_not_record=True,
    )

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    assert response["data"]["updateSubmission"]["doNotRecord"] is True

    submission.refresh_from_db()
    assert submission.do_not_record is True


def test_accepted_submission_can_edit_restricted_fields_after_cfp_deadline(
    graphql_client, user
):
    """Accepted submissions can edit title, abstract, and elevator_pitch when CFP is closed."""
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en",),
        durations=("10", "20"),
        active_cfp=False,  # CFP deadline is in the past
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        status=Submission.STATUS.accepted,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
    )

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_title={"en": "Updated Title After Deadline - Accepted"},
        new_abstract={"en": "Updated abstract after deadline - Accepted"},
        new_elevator_pitch={"en": "Updated elevator pitch after deadline - Accepted"},
    )

    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    assert (
        response["data"]["updateSubmission"]["title"]
        == "Updated Title After Deadline - Accepted"
    )
    assert (
        response["data"]["updateSubmission"]["abstract"]
        == "Updated abstract after deadline - Accepted"
    )
    assert (
        response["data"]["updateSubmission"]["elevatorPitch"]
        == "Updated elevator pitch after deadline - Accepted"
    )
    submission.refresh_from_db()
    assert submission.title.localize("en") == "Updated Title After Deadline - Accepted"
    assert (
        submission.abstract.localize("en")
        == "Updated abstract after deadline - Accepted"
    )
    assert (
        submission.elevator_pitch.localize("en")
        == "Updated elevator pitch after deadline - Accepted"
    )


def test_non_accepted_submission_cannot_edit_restricted_fields_after_cfp_deadline(
    graphql_client, user
):
    """Non-accepted submissions cannot edit title, abstract, or elevator_pitch when CFP is closed."""
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en",),
        durations=("10", "20"),
        active_cfp=False,  # CFP deadline is in the past
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        status=Submission.STATUS.proposed,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
    )

    original_title = submission.title.localize("en")
    original_abstract = submission.abstract.localize("en")
    original_elevator_pitch = submission.elevator_pitch.localize("en")

    graphql_client.force_login(user)

    response = _update_submission(
        graphql_client,
        submission=submission,
        new_title={"en": "Updated Title After Deadline"},
        new_abstract={"en": "Updated abstract after deadline"},
        new_elevator_pitch={"en": "Updated elevator pitch after deadline"},
    )

    assert response["data"]["updateSubmission"]["__typename"] == "SendSubmissionErrors"
    assert response["data"]["updateSubmission"]["errors"]["validationTitle"] == [
        "You cannot edit the title after the call for proposals deadline has passed."
    ]
    assert response["data"]["updateSubmission"]["errors"]["validationAbstract"] == [
        "You cannot edit the abstract after the call for proposals deadline has passed."
    ]
    assert response["data"]["updateSubmission"]["errors"][
        "validationElevatorPitch"
    ] == [
        "You cannot edit the elevator pitch after the call for proposals deadline has passed."
    ]
    submission.refresh_from_db()
    assert submission.title.localize("en") == original_title
    assert submission.abstract.localize("en") == original_abstract
    assert submission.elevator_pitch.localize("en") == original_elevator_pitch


def test_non_accepted_submission_can_edit_non_restricted_fields_after_cfp_deadline(
    graphql_client, user
):
    """Non-accepted submissions can edit non-restricted fields when CFP is closed."""
    conference = ConferenceFactory(
        topics=("life", "diy"),
        languages=("en",),
        durations=("10", "20"),
        active_cfp=False,  # CFP deadline is in the past
        audience_levels=("adult", "senior"),
        submission_types=("talk", "workshop"),
    )

    submission = SubmissionFactory(
        speaker_id=user.id,
        status=Submission.STATUS.proposed,
        custom_topic="life",
        custom_duration="10m",
        custom_audience_level="adult",
        custom_submission_type="talk",
        title=LazyI18nString({"en": "Original Title"}),
        abstract=LazyI18nString({"en": "Original Abstract"}),
        elevator_pitch=LazyI18nString({"en": "Original Elevator Pitch"}),
        languages=["en"],
        tags=["python", "ml"],
        conference=conference,
    )

    original_title = submission.title.localize("en")
    original_abstract = submission.abstract.localize("en")
    original_elevator_pitch = submission.elevator_pitch.localize("en")

    graphql_client.force_login(user)

    # Update non-restricted fields (tags, short_social_summary, do_not_record)
    # while keeping restricted fields unchanged
    response = _update_submission(
        graphql_client,
        submission=submission,
        new_title={"en": original_title},  # Keep original title
        new_abstract={"en": original_abstract},  # Keep original abstract
        new_elevator_pitch={
            "en": original_elevator_pitch
        },  # Keep original elevator pitch
        new_tag=submission.tags.last(),  # Change tag
        new_short_social_summary="Updated social summary",  # Change social summary
        new_do_not_record=True,  # Change do_not_record flag
    )

    # Should succeed since we're only updating non-restricted fields
    assert response["data"]["updateSubmission"]["__typename"] == "Submission"
    assert (
        response["data"]["updateSubmission"]["shortSocialSummary"]
        == "Updated social summary"
    )
    assert response["data"]["updateSubmission"]["doNotRecord"] is True

    # Verify restricted fields remain unchanged
    assert response["data"]["updateSubmission"]["title"] == original_title
    assert response["data"]["updateSubmission"]["abstract"] == original_abstract
    assert (
        response["data"]["updateSubmission"]["elevatorPitch"] == original_elevator_pitch
    )

    submission.refresh_from_db()
    assert submission.short_social_summary == "Updated social summary"
    assert submission.do_not_record is True
    assert submission.title.localize("en") == original_title
    assert submission.abstract.localize("en") == original_abstract
    assert submission.elevator_pitch.localize("en") == original_elevator_pitch
