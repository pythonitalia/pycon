import { useArgs } from "../shared/args";

export type Screen = {
  id: string;
  title: string;
  area: string;
  area_title: string;
  url: string;
};

type ReviewArgs = {
  reviewSessionId: number;
  itemId: number | null;
  screens: Screen[];
  screen: string;
};

export const useReviewArgs = () => {
  const { reviewSessionId, itemId, screens, screen } = useArgs() as ReviewArgs;
  const currentScreen = screens.find((item) => item.id === screen);
  const urlOf = (id: string) => screens.find((item) => item.id === id)?.url;

  return {
    reviewSessionId: String(reviewSessionId),
    itemId: itemId === null ? null : String(itemId),
    screens,
    currentScreen,
    startUrl: urlOf("review") ?? "",
    shortlistUrl: urlOf("shortlist"),
  };
};
