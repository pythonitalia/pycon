import { Button, Flex, Select, Text } from "@radix-ui/themes";
import { useEffect, useState } from "react";

import { MediaPartnershipStatus } from "../../types";
import type { BoardCommunity, Partnership } from "./drag-items";
import type { MediaPartnershipBoardFragmentFragment } from "./media-partnership-board.generated";

// Radix Select cannot hold an empty value, so "all" stands for no filter.
export const ALL = "all";
const UNASSIGNED = "unassigned";
const PUBLISHED_STATUSES = [
  MediaPartnershipStatus.Published,
  MediaPartnershipStatus.FollowUpSent,
];

export type BoardFilters = {
  kind: string;
  language: string;
  assignee: string;
  partnerIn: string;
  publishedOnly: boolean;
};

const NO_FILTERS: BoardFilters = {
  kind: ALL,
  language: ALL,
  assignee: ALL,
  partnerIn: ALL,
  publishedOnly: false,
};

const readFilters = (): BoardFilters => {
  const params = new URLSearchParams(window.location.search);
  return {
    kind: params.get("kind") ?? ALL,
    language: params.get("language") ?? ALL,
    assignee: params.get("assignee") ?? ALL,
    partnerIn: params.get("partner_in") ?? ALL,
    publishedOnly: params.get("published_only") === "1",
  };
};

const writeFilters = (filters: BoardFilters) => {
  const params = new URLSearchParams(window.location.search);
  const values: Record<string, string> = {
    kind: filters.kind,
    language: filters.language,
    assignee: filters.assignee,
    partner_in: filters.partnerIn,
    published_only: filters.publishedOnly ? "1" : ALL,
  };
  for (const [name, value] of Object.entries(values)) {
    if (value === ALL) {
      params.delete(name);
    } else {
      params.set(name, value);
    }
  }
  const query = params.toString();
  window.history.replaceState(
    null,
    "",
    `${window.location.pathname}${query ? `?${query}` : ""}`,
  );
};

export const useBoardFilters = () => {
  const [filters, setFilters] = useState(readFilters);

  useEffect(() => writeFilters(filters), [filters]);

  const update = (change: Partial<BoardFilters>) =>
    setFilters((current) => ({ ...current, ...change }));
  const clear = () => setFilters(NO_FILTERS);
  const isFiltering =
    filters.kind !== ALL ||
    filters.language !== ALL ||
    filters.assignee !== ALL ||
    filters.partnerIn !== ALL;

  return { filters, update, clear, isFiltering };
};

const matchesCommon = (
  item: { kind: string; languageCode: string },
  filters: BoardFilters,
) =>
  (filters.kind === ALL || item.kind === filters.kind) &&
  (filters.language === ALL || item.languageCode === filters.language);

export const partnershipMatches = (
  partnership: Partnership,
  filters: BoardFilters,
) =>
  matchesCommon(partnership, filters) &&
  (filters.assignee === ALL ||
    (filters.assignee === UNASSIGNED
      ? !partnership.assigneeName
      : partnership.assigneeName === filters.assignee));

export const communityMatches = (
  community: BoardCommunity,
  filters: BoardFilters,
) =>
  matchesCommon(community, filters) &&
  (filters.partnerIn === ALL ||
    community.editions.some(
      (edition) =>
        edition.conferenceCode === filters.partnerIn &&
        (!filters.publishedOnly || PUBLISHED_STATUSES.includes(edition.status)),
    ));

type FilterBarProps = {
  board: MediaPartnershipBoardFragmentFragment;
  filters: BoardFilters;
  isFiltering: boolean;
  onChange: (change: Partial<BoardFilters>) => void;
  onClear: () => void;
};

export const FilterBar = ({
  board,
  filters,
  isFiltering,
  onChange,
  onClear,
}: FilterBarProps) => {
  const languages = [
    ...new Set(
      [...board.partnerships, ...board.communities]
        .map((item) => item.languageCode)
        .filter(Boolean),
    ),
  ].sort();
  const assignees = [
    ...new Set(
      board.partnerships
        .map((partnership) => partnership.assigneeName)
        .filter(Boolean),
    ),
  ].sort();

  return (
    <Flex align="center" gap="3" wrap="wrap">
      <FilterSelect
        label="Kind"
        value={filters.kind}
        onChange={(kind) => onChange({ kind })}
        options={board.kinds.map((kind) => [kind.value, kind.label])}
        allLabel="All kinds"
      />
      <FilterSelect
        label="Language"
        value={filters.language}
        onChange={(language) => onChange({ language })}
        options={languages.map((code) => [code, code.toUpperCase()])}
        allLabel="All languages"
      />
      <FilterSelect
        label="Assignee"
        value={filters.assignee}
        onChange={(assignee) => onChange({ assignee })}
        options={[
          [UNASSIGNED, "Unassigned"],
          ...assignees.map((name): [string, string] => [name, name]),
        ]}
        allLabel="Everyone"
      />
      {isFiltering && (
        <Button size="1" variant="ghost" onClick={onClear}>
          Clear filters
        </Button>
      )}
    </Flex>
  );
};

type FilterSelectProps = {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: [string, string][];
  allLabel: string;
};

export const FilterSelect = ({
  label,
  value,
  onChange,
  options,
  allLabel,
}: FilterSelectProps) => (
  <Flex align="center" gap="2">
    <Text size="1" color="gray">
      {label}
    </Text>
    <Select.Root size="1" value={value} onValueChange={onChange}>
      <Select.Trigger />
      <Select.Content>
        <Select.Item value={ALL}>{allLabel}</Select.Item>
        {options.map(([optionValue, optionLabel]) => (
          <Select.Item key={optionValue} value={optionValue}>
            {optionLabel}
          </Select.Item>
        ))}
      </Select.Content>
    </Select.Root>
  </Flex>
);
