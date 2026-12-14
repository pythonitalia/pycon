import { ReviewLayout } from "./layout";
import { ReviewScreen } from "./review-screen";

export const ReviewRoot = ({
  reviewSessionId,
  itemId,
  screen,
  screens,
  breadcrumbs,
}) => {
  return (
    <ReviewLayout
      args={{ reviewSessionId, itemId, screen, screens, breadcrumbs }}
    >
      <ReviewScreen />
    </ReviewLayout>
  );
};
