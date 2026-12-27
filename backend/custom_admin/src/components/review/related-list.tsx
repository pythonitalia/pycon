import { Flex, Link, Text } from "@radix-ui/themes";
import { ExternalLink } from "./external-link";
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
    {items.map((item) =>
      item.newTab ? (
        <ExternalLink key={item.key} size="2" href={item.href}>
          {item.title}
        </ExternalLink>
      ) : (
        <Link key={item.key} size="2" href={item.href}>
          {item.title}
        </Link>
      ),
    )}
  </Flex>
);
