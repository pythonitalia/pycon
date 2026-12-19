import { Button, Flex, Select, Text } from "@radix-ui/themes";
import { useEffect, useState } from "react";

import type { BoardCommunity, Partnership } from "./drag-items";
import type { MediaPartnershipBoardFragmentFragment } from "./media-partnership-board.generated";

// Radix Select cannot hold an empty value, so "all" stands for no filter.
export const ALL = "all";
const UNASSIGNED = "unassigned";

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
  const values: Record<string, string | null> = {
    kind: filters.kind,
    language: filters.language,
    assignee: filters.assignee,
    partner_in: filters.partnerIn,
    published_only: filters.publishedOnly ? "1" : null,
  };
  for (const [name, value] of Object.entries(values)) {
    if (value === null || value === ALL) {
      params.delete(name);
    } else {
      params.set(name, value);
    }
  }
  const query = params.toString();
  const { pathname, hash } = window.location;
  window.history.replaceState(
    null,
    "",
    `${pathname}${query ? `?${query}` : ""}${hash}`,
  );
};

type Option = [value: string, label: string];

export type FilterOptions = {
  kinds: Option[];
  languages: Option[];
  assignees: Option[];
  partnerConferences: string[];
};

const byLabel = (a: Option, b: Option) => a[1].localeCompare(b[1]);

const filterOptions = (
  board: MediaPartnershipBoardFragmentFragment,
): FilterOptions => ({
  kinds: board.kinds.map((kind) => [kind.value, kind.label]),
  languages: [
    ...new Map(
      [...board.partnerships, ...board.communities]
        .filter((item) => item.languageCode)
        .map((item) => [item.languageCode, item.languageCode.toUpperCase()]),
    ),
  ].sort(byLabel),
  assignees: [
    [UNASSIGNED, "Unassigned"],
    ...[
      ...new Map(
        board.partnerships
          .filter((partnership) => partnership.assigneeId)
          .map((partnership) => [
            String(partnership.assigneeId),
            partnership.assigneeName,
          ]),
      ),
    ].sort(byLabel),
  ],
  partnerConferences: board.partnerConferences,
});

// A value from the URL with no matching option would filter with no control
// left on screen to change it.
const validFilters = (
  filters: BoardFilters,
  options: FilterOptions,
): BoardFilters => {
  const allowed = (value: string, values: string[]) =>
    values.includes(value) ? value : ALL;
  const values = (choices: Option[]) => choices.map(([value]) => value);
  const partnerIn = allowed(filters.partnerIn, options.partnerConferences);

  return {
    kind: allowed(filters.kind, values(options.kinds)),
    language: allowed(filters.language, values(options.languages)),
    assignee: allowed(filters.assignee, values(options.assignees)),
    partnerIn,
    publishedOnly: partnerIn !== ALL && filters.publishedOnly,
  };
};

export const useBoardFilters = (
  board: MediaPartnershipBoardFragmentFragment | undefined,
) => {
  const [requested, setRequested] = useState(readFilters);
  const options = board ? filterOptions(board) : null;
  const filters = options ? validFilters(requested, options) : requested;
  const filtersKey = JSON.stringify(filters);

  // filters is a new object on every render, so the effect keys on its JSON.
  // A dropped value leaves the state too: it must not come back when a later
  // reload adds its option.
  useEffect(() => {
    const valid: BoardFilters = JSON.parse(filtersKey);
    setRequested((current) =>
      JSON.stringify(current) === filtersKey ? current : valid,
    );
    writeFilters(valid);
  }, [filtersKey]);

  const update = (change: Partial<BoardFilters>) => {
    const next = { ...filters, ...change };
    setRequested({
      ...next,
      publishedOnly: next.partnerIn !== ALL && next.publishedOnly,
    });
  };
  const clear = () => setRequested(NO_FILTERS);
  const isFiltering =
    filters.kind !== ALL ||
    filters.language !== ALL ||
    filters.assignee !== ALL ||
    filters.partnerIn !== ALL;

  return { filters, options, update, clear, isFiltering };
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
      ? !partnership.assigneeId
      : partnership.assigneeId === filters.assignee));

export const communityMatches = (
  community: BoardCommunity,
  filters: BoardFilters,
) =>
  matchesCommon(community, filters) &&
  (filters.partnerIn === ALL ||
    community.editions.some(
      (edition) =>
        edition.conferenceCode === filters.partnerIn &&
        (!filters.publishedOnly || edition.isPublished),
    ));

type FilterBarProps = {
  options: FilterOptions;
  filters: BoardFilters;
  isFiltering: boolean;
  onChange: (change: Partial<BoardFilters>) => void;
  onClear: () => void;
};

export const FilterBar = ({
  options,
  filters,
  isFiltering,
  onChange,
  onClear,
}: FilterBarProps) => {
  return (
    <Flex align="center" gap="3" wrap="wrap">
      <FilterSelect
        label="Kind"
        value={filters.kind}
        onChange={(kind) => onChange({ kind })}
        options={options.kinds}
        allLabel="All kinds"
      />
      <FilterSelect
        label="Language"
        value={filters.language}
        onChange={(language) => onChange({ language })}
        options={options.languages}
        allLabel="All languages"
      />
      <FilterSelect
        label="Assignee"
        value={filters.assignee}
        onChange={(assignee) => onChange({ assignee })}
        options={options.assignees}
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
  options: Option[];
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
