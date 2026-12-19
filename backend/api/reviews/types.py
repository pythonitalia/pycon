from enum import Enum
from urllib.parse import urljoin

import strawberry
from django.conf import settings
from django.urls import reverse

from api.reviews.rendering import markdown_to_html
from countries import countries
from generic_forms.services import display_answers
from grants import models as grants_models
from participants import models as participants_models
from reviews import models as reviews_models
from reviews.adapters import get_review_adapter
from submissions import models as submissions_models


@strawberry.enum
class ReviewSessionType(Enum):
    PROPOSALS = "proposals"
    GRANTS = "grants"


@strawberry.type
class ScoreOption:
    id: strawberry.ID
    label: str
    numeric_value: int


@strawberry.type
class ReviewTag:
    id: strawberry.ID
    name: str


@strawberry.type
class ReviewSession:
    id: strawberry.ID
    session_type: ReviewSessionType
    score_options: list[ScoreOption]
    tags: list[ReviewTag]

    @classmethod
    def from_model(cls, review_session: reviews_models.ReviewSession):
        score_options = review_session.availablescoreoption_set.order_by(
            "-numeric_value"
        )

        return cls(
            id=review_session.id,
            session_type=ReviewSessionType(review_session.session_type),
            score_options=[
                ScoreOption(
                    id=option.id,
                    label=option.label,
                    numeric_value=option.numeric_value,
                )
                for option in score_options
            ],
            tags=[
                ReviewTag(id=tag.id, name=tag.name)
                for tag in get_review_adapter(review_session).get_used_tags(
                    review_session
                )
            ],
        )


@strawberry.type
class TextInLanguages:
    en: str | None
    it: str | None


@strawberry.type
class Ranking:
    tag: str
    rank: int
    total: int


@strawberry.type
class ReviewVote:
    id: strawberry.ID
    reviewer_name: str
    is_mine: bool
    score_label: str | None
    score_value: int | None
    comment: str


@strawberry.type
class MyVote:
    score_option_id: strawberry.ID | None
    comment: str
    private_comment: str


@strawberry.interface
class ReviewItem:
    id: strawberry.ID
    is_mine: bool
    votes: list[ReviewVote]
    my_vote: MyVote | None


@strawberry.type
class SpeakerGrant:
    status: str
    admin_url: str


@strawberry.type
class OtherProposal:
    id: strawberry.ID
    title: str


@strawberry.type
class ReviewParticipant:
    photo_url: str | None
    bio: str
    website: str
    twitter_handle: str
    instagram_handle: str
    mastodon_handle: str
    linkedin_url: str
    facebook_url: str
    admin_url: str

    @classmethod
    def from_model(cls, participant: participants_models.Participant | None):
        if not participant:
            return None

        return cls(
            photo_url=participant.photo_url,
            bio=participant.bio,
            website=participant.website,
            twitter_handle=participant.twitter_handle,
            instagram_handle=participant.instagram_handle,
            mastodon_handle=participant.mastodon_handle,
            linkedin_url=participant.linkedin_url,
            facebook_url=participant.facebook_url,
            admin_url=reverse(
                "admin:participants_participant_change", args=(participant.id,)
            ),
        )


def _get_participant(
    user_id: int | None, conference_id: int
) -> participants_models.Participant | None:
    return participants_models.Participant.objects.filter(
        user_id=user_id, conference_id=conference_id
    ).first()


@strawberry.type
class ReviewSpeaker:
    id: strawberry.ID
    full_name: str
    gender: str | None
    country: str | None
    participant: ReviewParticipant | None
    speaker_level: str | None
    previous_talk_video: str | None
    grant: SpeakerGrant | None
    proposals_count: int
    max_proposals: int | None
    other_proposals: list[OtherProposal]

    @classmethod
    def from_proposal(cls, proposal: submissions_models.Submission):
        speaker = proposal.speaker
        conference = proposal.conference
        participant = _get_participant(speaker.id, conference.id)
        grant = (
            grants_models.Grant.objects.of_user(speaker.id)
            .for_conference(conference.id)
            .first()
        )
        speaker_proposals = list(
            submissions_models.Submission.objects.non_cancelled()
            .for_conference(conference.id)
            .of_user(speaker.id)
            .order_by("created")
        )
        country = countries.get(code=speaker.country) if speaker.country else None

        return cls(
            id=speaker.id,
            full_name=speaker.full_name,
            gender=speaker.get_gender_display() if speaker.gender else None,
            country=country.name if country else None,
            participant=ReviewParticipant.from_model(participant),
            speaker_level=participant.get_speaker_level_display()
            if participant and participant.speaker_level
            else None,
            previous_talk_video=participant.previous_talk_video
            if participant
            else None,
            grant=SpeakerGrant(
                status=grant.get_status_display(),
                admin_url=reverse("admin:grants_grant_change", args=(grant.id,)),
            )
            if grant
            else None,
            proposals_count=len(speaker_proposals),
            max_proposals=conference.max_proposals_per_user,
            other_proposals=[
                OtherProposal(id=other.id, title=other.title.localize("en"))
                for other in speaker_proposals
                if other.id != proposal.id
            ],
        )


@strawberry.type
class ReviewProposal(ReviewItem):
    title: TextInLanguages
    elevator_pitch_html: TextInLanguages
    abstract_html: TextInLanguages
    notes: str
    tags: list[ReviewTag]
    type: str
    audience_level: str
    duration: int
    languages: list[str]
    rankings: list[Ranking]
    website_url: str
    admin_url: str
    speaker: ReviewSpeaker

    @classmethod
    def from_model(
        cls,
        proposal: submissions_models.Submission,
        review_session: reviews_models.ReviewSession,
        user,
    ):
        languages = [language.code for language in proposal.languages.all()]
        votes, my_vote = _build_votes(review_session, proposal.id, user)

        return cls(
            id=proposal.id,
            is_mine=proposal.speaker_id == user.id,
            votes=votes,
            my_vote=my_vote,
            title=_in_languages(proposal.title, languages),
            elevator_pitch_html=_in_languages(
                proposal.elevator_pitch, languages, markdown_to_html
            ),
            abstract_html=_in_languages(proposal.abstract, languages, markdown_to_html),
            notes=proposal.notes,
            tags=[ReviewTag(id=tag.id, name=tag.name) for tag in proposal.tags.all()],
            type=proposal.type.name,
            audience_level=proposal.audience_level.name,
            duration=proposal.duration.duration,
            languages=languages,
            rankings=[
                Ranking(
                    tag=ranking.tag.name if ranking.tag else "",
                    rank=ranking.rank,
                    total=ranking.total_submissions_per_tag,
                )
                for ranking in proposal.rankings.select_related("tag").order_by(
                    "tag__name"
                )
            ],
            website_url=urljoin(
                settings.FRONTEND_URL, f"/submission/{proposal.hashid}"
            ),
            admin_url=reverse(
                "admin:submissions_submission_change", args=(proposal.id,)
            ),
            speaker=ReviewSpeaker.from_proposal(proposal),
        )


@strawberry.type
class FormAnswer:
    label: str
    value: str


@strawberry.type
class PreviousGrant:
    conference: str
    status: str
    admin_url: str


@strawberry.type
class ReviewGrant(ReviewItem):
    name: str
    full_name: str
    nationality: str | None
    age_group: str | None
    gender: str | None
    occupation: str | None
    grant_type: list[str]
    need_visa: bool
    need_accommodation: bool
    needs_funds_for_travel: bool
    country_type: str | None
    departure_country: str | None
    departure_city: str | None
    why: str
    python_usage: str
    been_to_other_events: str
    community_contribution: str
    notes: str
    form_answers: list[FormAnswer]
    has_sent_proposal: bool
    previous_grants: list[PreviousGrant]
    participant: ReviewParticipant | None
    admin_url: str

    @classmethod
    def from_model(
        cls,
        grant: grants_models.Grant,
        review_session: reviews_models.ReviewSession,
        user,
    ):
        votes, my_vote = _build_votes(review_session, grant.id, user)
        previous_grants = (
            grants_models.Grant.objects.filter(
                user_id=grant.user_id,
                conference__organizer_id=grant.conference.organizer_id,
            )
            .exclude(conference_id=grant.conference_id)
            .select_related("conference")
            .order_by("-conference_id")
        )

        return cls(
            id=grant.id,
            is_mine=grant.user_id == user.id,
            votes=votes,
            my_vote=my_vote,
            name=grant.name,
            full_name=grant.full_name,
            nationality=grant.nationality,
            age_group=grant.get_age_group_display() if grant.age_group else None,
            gender=grant.get_gender_display() if grant.gender else None,
            occupation=grant.get_occupation_display() if grant.occupation else None,
            grant_type=[
                grants_models.Grant.GrantType(grant_type).label
                for grant_type in grant.grant_type
            ],
            need_visa=grant.need_visa,
            need_accommodation=grant.need_accommodation,
            needs_funds_for_travel=grant.needs_funds_for_travel,
            country_type=grant.get_country_type_display()
            if grant.country_type
            else None,
            departure_country=grant.get_departure_country_display()
            if grant.departure_country
            else None,
            departure_city=grant.departure_city,
            why=grant.why,
            python_usage=grant.python_usage,
            been_to_other_events=grant.been_to_other_events,
            community_contribution=grant.community_contribution,
            notes=grant.notes,
            form_answers=[
                FormAnswer(label=label, value=value)
                for label, value in display_answers(grant.form_answer)
            ]
            if grant.form_answer_id
            else [],
            has_sent_proposal=submissions_models.Submission.objects.non_cancelled()
            .for_conference(grant.conference_id)
            .of_user(grant.user_id)
            .exists(),
            previous_grants=[
                PreviousGrant(
                    conference=previous.conference.name,
                    status=previous.get_status_display(),
                    admin_url=reverse("admin:grants_grant_change", args=(previous.id,)),
                )
                for previous in previous_grants
            ],
            participant=ReviewParticipant.from_model(
                _get_participant(grant.user_id, grant.conference_id)
            ),
            admin_url=reverse("admin:grants_grant_change", args=(grant.id,)),
        )


def _build_votes(
    review_session: reviews_models.ReviewSession, item_id: int, user
) -> tuple[list[ReviewVote], MyVote | None]:
    adapter = get_review_adapter(review_session)
    votes = list(
        reviews_models.UserReview.objects.filter(
            review_session=review_session, **adapter.get_user_review_filter(item_id)
        )
        .select_related("user", "score")
        .order_by("created")
    )
    my_vote = next((vote for vote in votes if vote.user_id == user.id), None)
    if adapter.votes_are_blind:
        votes = [my_vote] if my_vote else []

    return (
        [
            ReviewVote(
                id=vote.id,
                reviewer_name=vote.user.display_name,
                is_mine=vote.user_id == user.id,
                score_label=vote.score.label if vote.score else None,
                score_value=vote.score.numeric_value if vote.score else None,
                comment=vote.comment,
            )
            for vote in votes
        ],
        MyVote(
            score_option_id=my_vote.score_id,
            comment=my_vote.comment,
            private_comment=my_vote.private_comment,
        )
        if my_vote
        else None,
    )


def _in_languages(
    text, language_codes: list[str], render=lambda value: value
) -> TextInLanguages:
    return TextInLanguages(
        en=render(text.localize("en")) if "en" in language_codes else None,
        it=render(text.localize("it")) if "it" in language_codes else None,
    )


_REVIEW_ITEM_TYPES = {
    reviews_models.ReviewSession.SessionType.PROPOSALS: ReviewProposal,
    reviews_models.ReviewSession.SessionType.GRANTS: ReviewGrant,
}


def get_review_item(
    review_session: reviews_models.ReviewSession, item_id: strawberry.ID, user
) -> ReviewProposal | ReviewGrant | None:
    item = get_review_adapter(review_session).get_item(review_session, item_id)
    if not item:
        return None

    return _REVIEW_ITEM_TYPES[review_session.session_type].from_model(
        item, review_session, user
    )
