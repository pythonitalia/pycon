import { Badge, Card, Flex, Text, TextField } from "@radix-ui/themes";
import clsx from "clsx";
import { useState } from "react";
import { useDrag } from "react-dnd";

import type { MediaPartnershipStatus } from "../../types";
import { type BoardCommunity, COMMUNITY_ITEM_TYPE } from "./drag-items";

type Props = {
  communities: BoardCommunity[];
  statusLabels: Map<MediaPartnershipStatus, string>;
};

export const CommunitiesColumn = ({ communities, statusLabels }: Props) => {
  const [search, setSearch] = useState("");
  const shown = communities.filter((community) =>
    community.name.toLowerCase().includes(search.trim().toLowerCase()),
  );

  return (
    <div className="w-64 shrink-0 rounded-md p-2 bg-[var(--gray-a2)] border border-dashed border-[var(--gray-a6)]">
      <Flex align="center" justify="between" px="1" mb="2">
        <Text size="2" weight="bold">
          Communities
        </Text>
        <Badge variant="soft" color="gray">
          {communities.length}
        </Badge>
      </Flex>
      <TextField.Root
        size="1"
        placeholder="Search"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      <Flex
        direction="column"
        gap="2"
        mt="2"
        className="max-h-[70vh] overflow-y-auto"
      >
        {shown.map((community) => (
          <CommunityCard
            key={community.id}
            community={community}
            statusLabels={statusLabels}
          />
        ))}
        {communities.length === 0 && (
          <Text size="1" color="gray">
            Every active community is on the board.
          </Text>
        )}
      </Flex>
    </div>
  );
};

const CommunityCard = ({
  community,
  statusLabels,
}: {
  community: BoardCommunity;
  statusLabels: Map<MediaPartnershipStatus, string>;
}) => {
  const [{ isDragging }, dragRef] = useDrag(
    () => ({
      type: COMMUNITY_ITEM_TYPE,
      item: { community },
      collect: (monitor) => ({ isDragging: monitor.isDragging() }),
    }),
    [community],
  );

  return (
    <Card
      ref={(node) => {
        dragRef(node);
      }}
      size="1"
      className={clsx("cursor-grab shrink-0", { "opacity-50": isDragging })}
    >
      <Flex direction="column" gap="1" align="start">
        <Flex align="center" gap="2">
          <Text size="2" weight="bold">
            {community.name}
          </Text>
          {community.languageCode && (
            <Badge variant="soft">{community.languageCode.toUpperCase()}</Badge>
          )}
        </Flex>
        <Text size="1" color="gray">
          {community.lastStatus
            ? `${community.lastConferenceCode}: ${statusLabels.get(community.lastStatus)}`
            : "Never a partner"}
        </Text>
      </Flex>
    </Card>
  );
};
