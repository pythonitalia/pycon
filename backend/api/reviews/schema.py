from strawberry.tools import create_type

from api.reviews.mutations.vote import vote
from api.reviews.queries.next_item_to_review import next_item_to_review
from api.reviews.queries.review_item import review_item
from api.reviews.queries.review_session import review_session

ReviewsQuery = create_type(
    "ReviewsQuery",
    [review_session, review_item, next_item_to_review],
)

ReviewsMutations = create_type("ReviewsMutations", [vote])
