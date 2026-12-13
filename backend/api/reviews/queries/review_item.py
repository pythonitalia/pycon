import strawberry

from api.context import Context
from api.reviews.permissions import CanReviewSession
from api.reviews.types import ReviewItem, get_review_item
from reviews import models


@strawberry.field(permission_classes=[CanReviewSession])
def review_item(
    info: strawberry.Info[Context],
    review_session_id: strawberry.ID,
    item_id: strawberry.ID,
) -> ReviewItem | None:
    review_session = models.ReviewSession.objects.get(id=review_session_id)
    return get_review_item(review_session, item_id, info.context.request.user)
