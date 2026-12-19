import { Badge, Card, Flex, Link, Text } from "@radix-ui/themes";
import clsx from "clsx";
import { useDrag, useDrop } from "react-dnd";

import type { MediaPartnershipStatus } from "../../types";
import type { MediaPartnershipBoardFragmentFragment } from "./media-partnership-board.generated";

export type Partnership =
  MediaPartnershipBoardFragmentFragment["partnerships"][number];

export type DraggedPartnership = { partnership: Partnership };

export const PARTNERSHIP_ITEM_TYPE = "mediaPartnership";

type Props = {
  partnership: Partnership;
  columnStatus: MediaPartnershipStatus;
  onDropBefore: (dragged: Partnership, target: Partnership) => void;
};

export const PartnershipCard = ({
  partnership,
  columnStatus,
  onDropBefore,
}: Props) => {
  const [{ isDragging }, dragRef] = useDrag(
    () => ({
      type: PARTNERSHIP_ITEM_TYPE,
      item: { partnership },
      collect: (monitor) => ({ isDragging: monitor.isDragging() }),
    }),
    [partnership],
  );

  const [{ isOver }, dropRef] = useDrop<
    DraggedPartnership,
    void,
    { isOver: boolean }
  >(
    () => ({
      accept: PARTNERSHIP_ITEM_TYPE,
      canDrop: (dragged) =>
        dragged.partnership.allowedStatuses.includes(columnStatus),
      drop: (dragged) => onDropBefore(dragged.partnership, partnership),
      collect: (monitor) => ({
        isOver: monitor.isOver() && monitor.canDrop(),
      }),
    }),
    [partnership, columnStatus, onDropBefore],
  );

  return (
    // The padding above the card is part of its drop target, so a drop in
    // the space between two cards lands between them.
    <div
      ref={(node) => {
        dropRef(node);
      }}
      className={clsx("pt-2 first:pt-0 border-t-2 border-transparent", {
        "border-[var(--accent-9)]": isOver,
      })}
    >
      <Card
        ref={(node) => {
          dragRef(node);
        }}
        size="1"
        className={clsx("cursor-grab", { "opacity-50": isDragging })}
      >
        <Flex direction="column" gap="1" align="start">
          <Flex align="center" gap="2">
            <Text size="2" weight="bold">
              {partnership.communityName}
            </Text>
            {partnership.languageCode && (
              <Badge variant="soft">
                {partnership.languageCode.toUpperCase()}
              </Badge>
            )}
          </Flex>
          {partnership.assigneeName && (
            <Text size="1" color="gray">
              {partnership.assigneeName}
            </Text>
          )}
          <Link
            size="1"
            href={`/admin/media_partners/mediapartnership/${partnership.id}/change/`}
            target="_blank"
            rel="noreferrer"
          >
            Edit
          </Link>
        </Flex>
      </Card>
    </div>
  );
};
