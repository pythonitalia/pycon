import { Callout, Flex, Heading, Spinner, Text } from "@radix-ui/themes";
import { startTransition, useState } from "react";

import type { MediaPartnershipStatus } from "../../types";
import { useCurrentConference } from "../utils/conference";
import type { Partnership } from "./card";
import { Column } from "./column";
import {
  MediaPartnershipBoardDocument,
  useMediaPartnershipBoardSuspenseQuery,
} from "./media-partnership-board.generated";
import { useMoveMediaPartnershipMutation } from "./move-media-partnership.generated";

export const Board = () => {
  const { conferenceId } = useCurrentConference();
  const { data, error, refetch } = useMediaPartnershipBoardSuspenseQuery({
    variables: { conferenceId },
    errorPolicy: "all",
  });
  const [moveError, setMoveError] = useState<string | null>(null);
  const [movePartnership, { loading: isMoving }] =
    useMoveMediaPartnershipMutation({
      update(cache, { data }) {
        const result = data?.moveMediaPartnership;
        if (result?.__typename !== "MediaPartnershipBoard") {
          return;
        }

        // The board has no id, so Apollo cannot merge the result into the
        // board query on its own.
        cache.writeQuery({
          query: MediaPartnershipBoardDocument,
          variables: { conferenceId },
          data: { mediaPartnershipBoard: result },
        });
      },
    });

  if (error || !data?.mediaPartnershipBoard) {
    return (
      <Text color="red">
        Something went wrong. Make sure you have the right permissions.
      </Text>
    );
  }

  // A transition keeps the board and the error on screen: a plain refetch
  // suspends and shows the full-page spinner.
  const reload = () => startTransition(() => void refetch());

  const move = async (
    partnership: Partnership,
    status: MediaPartnershipStatus,
    position: number,
  ) => {
    if (isMoving) {
      return;
    }

    setMoveError(null);
    try {
      const result = await movePartnership({
        variables: {
          input: { conferenceId, id: partnership.id, status, position },
        },
      });
      const moved = result.data?.moveMediaPartnership;
      if (moved?.__typename === "MoveMediaPartnershipError") {
        setMoveError(moved.message);
        reload();
      }
    } catch (e) {
      setMoveError(e instanceof Error ? e.message : String(e));
      reload();
    }
  };

  const { statuses, partnerships } = data.mediaPartnershipBoard;

  return (
    <Flex direction="column" gap="4">
      <Flex align="center" gap="3">
        <Heading size="6">Media partners</Heading>
        {isMoving && <Spinner />}
      </Flex>

      {moveError && (
        <Callout.Root color="red">
          <Callout.Text>{moveError}</Callout.Text>
        </Callout.Root>
      )}

      <Flex gap="3" align="start" className="overflow-x-auto pb-4">
        {statuses.map((status) => (
          <Column
            key={status.value}
            status={status.value}
            label={status.label}
            partnerships={partnerships.filter(
              (partnership) => partnership.status === status.value,
            )}
            onMove={move}
          />
        ))}
      </Flex>
    </Flex>
  );
};
