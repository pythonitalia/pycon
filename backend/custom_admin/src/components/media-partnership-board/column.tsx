import { Badge, Flex, Text } from "@radix-ui/themes";
import clsx from "clsx";
import { useDrop } from "react-dnd";

import type { MediaPartnershipStatus } from "../../types";
import {
  type DraggedPartnership,
  PARTNERSHIP_ITEM_TYPE,
  type Partnership,
  PartnershipCard,
} from "./card";

type Props = {
  status: MediaPartnershipStatus;
  label: string;
  partnerships: Partnership[];
  onMove: (
    partnership: Partnership,
    status: MediaPartnershipStatus,
    position: number,
  ) => void;
};

export const Column = ({ status, label, partnerships, onMove }: Props) => {
  const without = (dragged: Partnership) =>
    partnerships.filter((partnership) => partnership.id !== dragged.id);

  const dropBefore = (dragged: Partnership, target: Partnership) => {
    if (dragged.id === target.id) {
      return;
    }

    const position = without(dragged).findIndex(
      (partnership) => partnership.id === target.id,
    );
    onMove(dragged, status, position);
  };

  const [{ isDragging, isOver, canDrop }, dropRef] = useDrop<
    DraggedPartnership,
    void,
    { isDragging: boolean; isOver: boolean; canDrop: boolean }
  >(
    () => ({
      accept: PARTNERSHIP_ITEM_TYPE,
      canDrop: ({ partnership }) =>
        partnership.allowedStatuses.includes(status),
      drop: ({ partnership }, monitor) => {
        if (monitor.didDrop()) {
          return;
        }

        onMove(partnership, status, without(partnership).length);
      },
      collect: (monitor) => ({
        isDragging: monitor.getItemType() === PARTNERSHIP_ITEM_TYPE,
        isOver: monitor.isOver({ shallow: true }),
        canDrop: monitor.canDrop(),
      }),
    }),
    [status, partnerships, onMove],
  );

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
      <Flex align="center" justify="between" mb="2" px="1">
        <Text size="2" weight="bold">
          {label}
        </Text>
        <Badge variant="soft" color="gray">
          {partnerships.length}
        </Badge>
      </Flex>

      <Flex direction="column">
        {partnerships.map((partnership) => (
          <PartnershipCard
            key={partnership.id}
            partnership={partnership}
            columnStatus={status}
            onDropBefore={dropBefore}
          />
        ))}
      </Flex>
    </div>
  );
};
