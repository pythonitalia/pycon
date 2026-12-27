import { DataList, Heading } from "@radix-ui/themes";
import { CollapsibleCard } from "./collapsible-card";

const FACT_LABEL_MIN_WIDTH = "140px";

export type Fact = [label: string, value: React.ReactNode];

export const isEmpty = (value: React.ReactNode) =>
  value === null || value === undefined || value === "";

export const yesNo = (value: boolean) => (value ? "Yes" : "No");

export const FactList = ({ facts }: { facts: Fact[] }) => {
  const shown = facts.filter(([, value]) => !isEmpty(value));
  if (shown.length === 0) {
    return null;
  }

  return (
    <DataList.Root size="2">
      {shown.map(([label, value]) => (
        <DataList.Item key={label}>
          <DataList.Label minWidth={FACT_LABEL_MIN_WIDTH}>
            {label}
          </DataList.Label>
          <DataList.Value>{value}</DataList.Value>
        </DataList.Item>
      ))}
    </DataList.Root>
  );
};

export const FactsCard = ({
  title,
  facts,
}: {
  title: string;
  facts: Fact[];
}) => (
  <CollapsibleCard
    summary={
      <Heading as="h3" size="3">
        {title}
      </Heading>
    }
  >
    <FactList facts={facts} />
  </CollapsibleCard>
);
