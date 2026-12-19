import { Button, Flex, Select, Text } from "@radix-ui/themes";

import {
  ALL,
  type BoardFilters,
  type FilterOptions,
  type Option,
} from "./use-board-filters";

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
