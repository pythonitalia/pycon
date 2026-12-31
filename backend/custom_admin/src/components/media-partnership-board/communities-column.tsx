import { Badge, Card, Checkbox, Flex, Text, TextField } from "@radix-ui/themes";
import clsx from "clsx";
import { useState } from "react";
import { useDrag } from "react-dnd";

import type { MediaPartnershipStatus } from "../../types";
import { type BoardCommunity, COMMUNITY_ITEM_TYPE } from "./drag-items";
import { FilterSelect } from "./filter-bar";
import { ALL, type BoardFilters } from "./use-board-filters";

type Props = {
  communities: BoardCommunity[];
  total: number;
  statusLabels: Map<MediaPartnershipStatus, string>;
  partnerConferences: string[];
  filters: BoardFilters;
  onChange: (change: Partial<BoardFilters>) => void;
};

export const CommunitiesColumn = ({
  communities,
  total,
  statusLabels,
  partnerConferences,
  filters,
  onChange,
}: Props) => {
  const [search, setSearch] = useState("");
  const query = search.trim().toLowerCase();
  const shown = communities.filter((community) =>
    community.name.toLowerCase().includes(query),
  );

  return (
    <div className="w-64 shrink-0 rounded-md p-2 bg-[var(--gray-a2)] border border-dashed border-[var(--gray-a6)]">
      <Flex align="center" justify="between" px="1" mb="2">
        <Text size="2" weight="bold">
          Communities
        </Text>
        <Badge variant="soft" color="gray">
          {shown.length === total ? total : `${shown.length}/${total}`}
        </Badge>
      </Flex>
      <TextField.Root
        size="1"
        placeholder="Search"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      {partnerConferences.length > 0 && (
        <Flex direction="column" gap="2" mt="2" px="1">
          <FilterSelect
            label="Partner in"
            value={filters.partnerIn}
            onChange={(partnerIn) => onChange({ partnerIn })}
            options={partnerConferences.map((code) => [code, code])}
            allLabel="Any conference"
          />
          <Text as="label" size="1" color="gray">
            <Flex gap="2" align="center">
              <Checkbox
                size="1"
                checked={filters.publishedOnly}
                disabled={filters.partnerIn === ALL}
                onCheckedChange={(checked) =>
                  onChange({ publishedOnly: checked === true })
                }
              />
              Only published
            </Flex>
          </Text>
        </Flex>
      )}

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
        {shown.length === 0 && (
          <Text size="1" color="gray">
            {total === 0
              ? "Every active community is on the board."
              : "No community matches."}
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
