import { Badge, Button, Card, Flex, Link, Text } from "@radix-ui/themes";
import clsx from "clsx";
import { useDrag, useDrop } from "react-dnd";

import { MediaPartnershipStatus } from "../../types";
import { useDjangoAdminEditor } from "../shared/django-admin-editor-modal/context";
import {
  BOARD_ITEM_TYPES,
  type DraggedItem,
  PARTNERSHIP_ITEM_TYPE,
  type Partnership,
  canDropIn,
} from "./drag-items";
import { InvitationButton } from "./invitation-button";

type Props = {
  partnership: Partnership;
  columnStatus: MediaPartnershipStatus;
  onDropBefore: (item: DraggedItem, target: Partnership) => void;
  onInvite: (partnership: Partnership) => void;
};

const canBeInvited = (partnership: Partnership) =>
  partnership.status !== MediaPartnershipStatus.Contacted &&
  partnership.allowedStatuses.includes(MediaPartnershipStatus.Contacted);

export const PartnershipCard = ({
  partnership,
  columnStatus,
  onDropBefore,
  onInvite,
}: Props) => {
  const { open } = useDjangoAdminEditor();
  const changePath = `/media_partners/mediapartnership/${partnership.id}/change/`;

  const [{ isDragging }, dragRef] = useDrag(
    () => ({
      type: PARTNERSHIP_ITEM_TYPE,
      item: { partnership },
      collect: (monitor) => ({ isDragging: monitor.isDragging() }),
    }),
    [partnership],
  );

  const [{ isOver }, dropRef] = useDrop<DraggedItem, void, { isOver: boolean }>(
    () => ({
      accept: BOARD_ITEM_TYPES,
      canDrop: (item) => canDropIn(columnStatus, item),
      drop: (item) => onDropBefore(item, partnership),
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
      className={clsx("pt-2 border-t-2 border-transparent", {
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
          <Flex align="center" gap="3" wrap="wrap">
            <Button size="1" variant="ghost" onClick={() => open(changePath)}>
              Edit
            </Button>
            <Link
              size="1"
              href={`/admin${changePath}`}
              target="_blank"
              rel="noreferrer"
            >
              Open in new tab
            </Link>
          </Flex>
          {canBeInvited(partnership) && (
            <InvitationButton partnership={partnership} onSend={onInvite} />
          )}
        </Flex>
      </Card>
    </div>
  );
};
