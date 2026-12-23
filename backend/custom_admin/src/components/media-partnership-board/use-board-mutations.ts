import type { ApolloCache } from "@apollo/client";

import type { MediaPartnershipStatus } from "../../types";
import { useAddMediaPartnershipMutation } from "./add-media-partnership.generated";
import type { BoardCommunity, Partnership } from "./drag-items";
import {
  MediaPartnershipBoardDocument,
  type MediaPartnershipBoardFragmentFragment,
} from "./media-partnership-board.generated";
import { useMoveMediaPartnershipMutation } from "./move-media-partnership.generated";
import { useSendMediaPartnerInvitationMutation } from "./send-media-partner-invitation.generated";

type BoardResult =
  | ({
      __typename: "MediaPartnershipBoard";
    } & MediaPartnershipBoardFragmentFragment)
  | {
      __typename:
        | "MoveMediaPartnershipError"
        | "AddMediaPartnershipError"
        | "SendMediaPartnerInvitationError";
      message: string;
    }
  | null
  | undefined;

const refusalOf = (result: BoardResult) =>
  result && result.__typename !== "MediaPartnershipBoard"
    ? result.message
    : null;

// Each action returns the server's refusal message, or null once saved.
export const useBoardMutations = (conferenceId: string) => {
  // The board has no id, so Apollo cannot merge a mutation result into the
  // board query on its own.
  const writeBoard = (cache: ApolloCache<unknown>, result: BoardResult) => {
    if (result?.__typename === "MediaPartnershipBoard") {
      cache.writeQuery({
        query: MediaPartnershipBoardDocument,
        variables: { conferenceId },
        data: { mediaPartnershipBoard: result },
      });
    }
  };

  const [movePartnership, { loading: isMoving }] =
    useMoveMediaPartnershipMutation({
      update: (cache, { data }) =>
        writeBoard(cache, data?.moveMediaPartnership),
    });
  const [addPartnership, { loading: isAdding }] =
    useAddMediaPartnershipMutation({
      update: (cache, { data }) => writeBoard(cache, data?.addMediaPartnership),
    });
  const [sendInvitation, { loading: isInviting }] =
    useSendMediaPartnerInvitationMutation({
      update: (cache, { data }) =>
        writeBoard(cache, data?.sendMediaPartnerInvitation),
    });

  const move = async (
    partnership: Partnership,
    status: MediaPartnershipStatus,
    position: number,
  ) => {
    const { data } = await movePartnership({
      variables: {
        input: { conferenceId, id: partnership.id, status, position },
      },
    });
    return refusalOf(data?.moveMediaPartnership);
  };

  const add = async (community: BoardCommunity, position: number) => {
    const { data } = await addPartnership({
      variables: {
        input: { conferenceId, communityId: community.id, position },
      },
    });
    return refusalOf(data?.addMediaPartnership);
  };

  const invite = async (partnership: Partnership) => {
    const { data } = await sendInvitation({
      variables: { input: { conferenceId, id: partnership.id } },
    });
    return refusalOf(data?.sendMediaPartnerInvitation);
  };

  return { move, add, invite, isSaving: isMoving || isAdding || isInviting };
};
