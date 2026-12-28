import type { ApolloCache } from "@apollo/client";
import { Callout, Flex, Heading, Spinner, Text } from "@radix-ui/themes";
import { startTransition, useEffect, useRef, useState } from "react";

import type { MediaPartnershipStatus } from "../../types";
import { useDjangoAdminEditor } from "../shared/django-admin-editor-modal/context";
import { useCurrentConference } from "../utils/conference";
import { useAddMediaPartnershipMutation } from "./add-media-partnership.generated";
import { Column } from "./column";
import { CommunitiesColumn } from "./communities-column";
import type { BoardCommunity, Partnership } from "./drag-items";
import {
  FilterBar,
  communityMatches,
  partnershipMatches,
  useBoardFilters,
} from "./filters";
import {
  MediaPartnershipBoardDocument,
  type MediaPartnershipBoardFragmentFragment,
  useMediaPartnershipBoardSuspenseQuery,
} from "./media-partnership-board.generated";
import { useMoveMediaPartnershipMutation } from "./move-media-partnership.generated";
import { useSendMediaPartnerInvitationMutation } from "./send-media-partner-invitation.generated";

export const Board = () => {
  const { conferenceId } = useCurrentConference();
  const { data, error, refetch } = useMediaPartnershipBoardSuspenseQuery({
    variables: { conferenceId },
    errorPolicy: "all",
  });
  const [saveError, setSaveError] = useState<string | null>(null);
  const { filters, options, update, clear, isFiltering } = useBoardFilters(
    data?.mediaPartnershipBoard,
  );

  // The board has no id, so Apollo cannot merge a mutation result into the
  // board query on its own.
  const writeBoard = (
    cache: ApolloCache<unknown>,
    board: MediaPartnershipBoardFragmentFragment,
  ) =>
    cache.writeQuery({
      query: MediaPartnershipBoardDocument,
      variables: { conferenceId },
      data: { mediaPartnershipBoard: board },
    });

  const [movePartnership, { loading: isMoving }] =
    useMoveMediaPartnershipMutation({
      update(cache, { data }) {
        const result = data?.moveMediaPartnership;
        if (result?.__typename === "MediaPartnershipBoard") {
          writeBoard(cache, result);
        }
      },
    });
  const [addPartnership, { loading: isAdding }] =
    useAddMediaPartnershipMutation({
      update(cache, { data }) {
        const result = data?.addMediaPartnership;
        if (result?.__typename === "MediaPartnershipBoard") {
          writeBoard(cache, result);
        }
      },
    });
  const [sendInvitation, { loading: isInviting }] =
    useSendMediaPartnerInvitationMutation({
      update(cache, { data }) {
        const result = data?.sendMediaPartnerInvitation;
        if (result?.__typename === "MediaPartnershipBoard") {
          writeBoard(cache, result);
        }
      },
    });
  const isSaving = isMoving || isAdding || isInviting;

  // A save in the admin editor changes the board behind Apollo's back.
  const { isOpen: isEditorOpen } = useDjangoAdminEditor();
  const wasEditorOpen = useRef(false);
  useEffect(() => {
    if (wasEditorOpen.current && !isEditorOpen) {
      startTransition(() => void refetch());
    }
    wasEditorOpen.current = isEditorOpen;
  }, [isEditorOpen, refetch]);

  if (error || !data?.mediaPartnershipBoard || !options) {
    return (
      <Text color="red">
        Something went wrong. Make sure you have the right permissions.
      </Text>
    );
  }

  // A transition keeps the board and the error on screen: a plain refetch
  // suspends and shows the full-page spinner.
  const reload = () => startTransition(() => void refetch());

  // Runs one change at a time and returns the refusal message, if any.
  const save = async (change: () => Promise<string | null>) => {
    if (isSaving) {
      return;
    }

    setSaveError(null);
    try {
      const refusal = await change();
      if (refusal) {
        setSaveError(refusal);
        reload();
      }
    } catch (e) {
      setSaveError(e instanceof Error ? e.message : String(e));
      reload();
    }
  };

  const move = (
    partnership: Partnership,
    status: MediaPartnershipStatus,
    position: number,
  ) =>
    save(async () => {
      const result = await movePartnership({
        variables: {
          input: { conferenceId, id: partnership.id, status, position },
        },
      });
      const moved = result.data?.moveMediaPartnership;
      return moved?.__typename === "MoveMediaPartnershipError"
        ? moved.message
        : null;
    });

  const add = (community: BoardCommunity, position: number) =>
    save(async () => {
      const result = await addPartnership({
        variables: {
          input: { conferenceId, communityId: community.id, position },
        },
      });
      const added = result.data?.addMediaPartnership;
      return added?.__typename === "AddMediaPartnershipError"
        ? added.message
        : null;
    });

  const invite = (partnership: Partnership) =>
    save(async () => {
      const result = await sendInvitation({
        variables: { input: { conferenceId, id: partnership.id } },
      });
      const sent = result.data?.sendMediaPartnerInvitation;
      return sent?.__typename === "SendMediaPartnerInvitationError"
        ? sent.message
        : null;
    });

  const board = data.mediaPartnershipBoard;
  const { statuses, partnerships, communities, canAddPartnerships } = board;
  const statusLabels = new Map(
    statuses.map((status) => [status.value, status.label]),
  );

  return (
    <Flex direction="column" gap="4">
      <Flex align="center" gap="3">
        <Heading size="6">Media partners</Heading>
        {isSaving && <Spinner />}
      </Flex>

      <FilterBar
        options={options}
        filters={filters}
        isFiltering={isFiltering}
        onChange={update}
        onClear={clear}
      />

      {saveError && (
        <Callout.Root color="red">
          <Callout.Text>{saveError}</Callout.Text>
        </Callout.Root>
      )}

      <Flex gap="3" align="start" className="overflow-x-auto pb-4">
        {canAddPartnerships && (
          <CommunitiesColumn
            communities={communities.filter((community) =>
              communityMatches(community, filters),
            )}
            total={communities.length}
            statusLabels={statusLabels}
            partnerConferences={board.partnerConferences}
            filters={filters}
            onChange={update}
          />
        )}
        {statuses.map((status) => (
          <Column
            key={status.value}
            status={status.value}
            label={status.label}
            partnerships={partnerships.filter(
              (partnership) => partnership.status === status.value,
            )}
            isShown={(partnership) => partnershipMatches(partnership, filters)}
            onMove={move}
            onAdd={add}
            onInvite={invite}
          />
        ))}
      </Flex>
    </Flex>
  );
};
