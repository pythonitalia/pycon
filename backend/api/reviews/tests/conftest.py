import pytest
from django.contrib.auth.models import Permission

from grants.tests.factories import GrantFactory
from reviews import models
from reviews.tests.factories import (
    AvailableScoreOptionFactory,
    ReviewSessionFactory,
    UserReviewFactory,
)
from submissions.tests.factories import SubmissionFactory
from users.tests.factories import UserFactory


@pytest.fixture
def make_reviewer():
    def _make_reviewer(conference):
        user = UserFactory(is_staff=True)
        user.admin_conferences.add(conference)
        user.user_permissions.add(
            *Permission.objects.filter(
                codename__in=["review_reviewsession", "view_submission", "view_grant"]
            )
        )
        return user

    return _make_reviewer


def _review_session(session_type):
    review_session = ReviewSessionFactory(
        session_type=session_type, status=models.ReviewSession.Status.REVIEWING
    )
    AvailableScoreOptionFactory(review_session=review_session, numeric_value=1)
    return review_session


@pytest.fixture
def proposals_review_session():
    return _review_session(models.ReviewSession.SessionType.PROPOSALS)


@pytest.fixture
def grants_review_session():
    return _review_session(models.ReviewSession.SessionType.GRANTS)


@pytest.fixture(params=["proposals", "grants"])
def review_session(request):
    return _review_session(request.param)


@pytest.fixture
def make_item():
    def _make_item(review_session, **kwargs):
        kwargs.setdefault("conference", review_session.conference)
        if review_session.is_proposals_review:
            return SubmissionFactory(**kwargs)
        return GrantFactory(**kwargs)

    return _make_item


@pytest.fixture
def make_vote():
    def _make_vote(review_session, item, **kwargs):
        item_field = "proposal" if review_session.is_proposals_review else "grant"
        return UserReviewFactory(
            review_session=review_session, **{item_field: item}, **kwargs
        )

    return _make_vote
