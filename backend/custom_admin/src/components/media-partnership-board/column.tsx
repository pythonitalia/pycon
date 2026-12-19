import { Badge, Flex, Text } from "@radix-ui/themes";
import clsx from "clsx";
import { useDrop } from "react-dnd";

import type { MediaPartnershipStatus } from "../../types";
import { PartnershipCard } from "./card";
import {
  BOARD_ITEM_TYPES,
  type BoardCommunity,
  type DraggedItem,
  type Partnership,
  canDropIn,
} from "./drag-items";

type Props = {
  status: MediaPartnershipStatus;
  label: string;
  partnerships: Partnership[];
  isShown: (partnership: Partnership) => boolean;
  onMove: (
    partnership: Partnership,
    status: MediaPartnershipStatus,
    position: number,
  ) => void;
  onAdd: (community: BoardCommunity, position: number) => void;
  onInvite: (partnership: Partnership) => void;
};

export const Column = ({
  status,
  label,
  partnerships,
  isShown,
  onMove,
  onAdd,
  onInvite,
}: Props) => {
  // Positions count every card of the column, shown or filtered out. They
  // count the cards the item lands among, so a card that moves
  // inside its own column is left out.
  const others = (item: DraggedItem) =>
    "partnership" in item
      ? partnerships.filter(
          (partnership) => partnership.id !== item.partnership.id,
        )
      : partnerships;

  const place = (item: DraggedItem, position: number) => {
    if ("partnership" in item) {
      onMove(item.partnership, status, position);
    } else {
      onAdd(item.community, position);
    }
  };

  const dropBefore = (item: DraggedItem, target: Partnership) => {
    if ("partnership" in item && item.partnership.id === target.id) {
      return;
    }

    place(
      item,
      others(item).findIndex((partnership) => partnership.id === target.id),
    );
  };

  const [{ isDragging, isOver, canDrop }, dropRef] = useDrop<
    DraggedItem,
    void,
    { isDragging: boolean; isOver: boolean; canDrop: boolean }
  >(
    () => ({
      accept: BOARD_ITEM_TYPES,
      canDrop: (item) => canDropIn(status, item),
      drop: (item, monitor) => {
        if (monitor.didDrop()) {
          return;
        }

        place(item, others(item).length);
      },
      collect: (monitor) => ({
        isDragging: BOARD_ITEM_TYPES.includes(String(monitor.getItemType())),
        isOver: monitor.isOver({ shallow: true }),
        canDrop: monitor.canDrop(),
      }),
    }),
    [status, partnerships, onMove, onAdd],
  );

  const shown = partnerships.filter(isShown);

  return (
    <div
      ref={(node) => {
        dropRef(node);
      }}
      className={clsx(
        "w-64 shrink-0 rounded-md p-2 min-h-48 bg-[var(--gray-a3)] transition-opacity",
        {
          "opacity-40": isDragging && !canDrop,
          "outline outline-2 outline-[var(--accent-9)]": isOver && canDrop,
        },
      )}
    >
      <Flex align="center" justify="between" px="1">
        <Text size="2" weight="bold">
          {label}
        </Text>
        <Badge variant="soft" color="gray">
          {shown.length === partnerships.length
            ? partnerships.length
            : `${shown.length}/${partnerships.length}`}
        </Badge>
      </Flex>

      <Flex direction="column">
        {shown.map((partnership) => (
          <PartnershipCard
            key={partnership.id}
            partnership={partnership}
            columnStatus={status}
            onDropBefore={dropBefore}
            onInvite={onInvite}
          />
        ))}
      </Flex>
    </div>
  );
};
