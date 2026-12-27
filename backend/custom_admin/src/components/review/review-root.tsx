import { ReviewLayout } from "./layout";
import { ReviewScreen } from "./review-screen";

// Props arrive as JSON strings from the Astro template; ArgsProvider parses them.
type Props = {
  reviewSessionId: string;
  itemId: string;
  screen: string;
  screens: string;
  breadcrumbs: string;
};

export const ReviewRoot = ({
  reviewSessionId,
  itemId,
  screen,
  screens,
  breadcrumbs,
}: Props) => {
  return (
    <ReviewLayout
      args={{ reviewSessionId, itemId, screen, screens, breadcrumbs }}
    >
      <ReviewScreen />
    </ReviewLayout>
  );
};
