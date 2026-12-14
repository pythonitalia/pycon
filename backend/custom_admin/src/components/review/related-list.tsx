import { Flex, Link, Text } from "@radix-ui/themes";
import { SectionLabel } from "./section";

export type RelatedItem = {
  key: string;
  title: string;
  href: string;
  newTab?: boolean;
};

type Props = {
  label: string;
  items: RelatedItem[];
  empty: string;
};

export const RelatedList = ({ label, items, empty }: Props) => (
  <Flex direction="column" gap="1">
    <SectionLabel>{label}</SectionLabel>
    {items.length === 0 && (
      <Text size="2" color="gray">
        {empty}
      </Text>
    )}
    {items.map((item) => (
      <Link
        key={item.key}
        size="2"
        href={item.href}
        {...(item.newTab && { target: "_blank", rel: "noreferrer" })}
      >
        {item.title}
      </Link>
    ))}
  </Flex>
);
