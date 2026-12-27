from typing import Annotated

import strawberry

from api.context import Context
from api.reviews.permissions import CanReviewSession
from api.reviews.types import ReviewGrant, ReviewProposal, get_review_item
from api.types import NotFound, VotingClosed
from reviews import models
from reviews.adapters import get_review_adapter


@strawberry.input
class VoteInput:
    review_session_id: strawberry.ID
    item_id: strawberry.ID
    score_option_id: strawberry.ID | None
    comment: str | None = None
    private_comment: str | None = None


VoteResult = Annotated[
    ReviewProposal | ReviewGrant | NotFound | VotingClosed,
    strawberry.union(name="VoteResult"),
]


@strawberry.field(permission_classes=[CanReviewSession])
def vote(info: strawberry.Info[Context], input: VoteInput) -> VoteResult:
    review_session = models.ReviewSession.objects.get(id=input.review_session_id)
    user = info.context.request.user

    if not review_session.can_review_items:
        return VotingClosed()

    adapter = get_review_adapter(review_session)
    score_option = (
        review_session.availablescoreoption_set.filter(id=input.score_option_id).first()
        if input.score_option_id
        else None
    )

    if not adapter.get_item(review_session, input.item_id) or (
        input.score_option_id and not score_option
    ):
        return NotFound()

    defaults = {"score": score_option}
    if input.comment is not None:
        defaults["comment"] = input.comment
    if input.private_comment is not None:
        defaults["private_comment"] = input.private_comment

    models.UserReview.objects.update_or_create(
        user=user,
        review_session=review_session,
        **adapter.get_user_review_create_values(int(input.item_id)),
        defaults=defaults,
    )

    return get_review_item(review_session, input.item_id, user) or NotFound()
