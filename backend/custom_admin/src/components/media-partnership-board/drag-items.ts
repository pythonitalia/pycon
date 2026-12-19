import { MediaPartnershipStatus } from "../../types";
import type { MediaPartnershipBoardFragmentFragment } from "./media-partnership-board.generated";

export type Partnership =
  MediaPartnershipBoardFragmentFragment["partnerships"][number];

export type BoardCommunity =
  MediaPartnershipBoardFragmentFragment["communities"][number];

export const PARTNERSHIP_ITEM_TYPE = "mediaPartnership";
export const COMMUNITY_ITEM_TYPE = "mediaPartnerCommunity";
export const BOARD_ITEM_TYPES = [PARTNERSHIP_ITEM_TYPE, COMMUNITY_ITEM_TYPE];

export type DraggedItem =
  | { partnership: Partnership }
  | { community: BoardCommunity };

export const canDropIn = (status: MediaPartnershipStatus, item: DraggedItem) =>
  "partnership" in item
    ? item.partnership.allowedStatuses.includes(status)
    : status === MediaPartnershipStatus.ToContact;
