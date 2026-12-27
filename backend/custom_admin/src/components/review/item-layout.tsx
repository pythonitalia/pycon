import { Badge, Button, Flex, Grid, Heading } from "@radix-ui/themes";
import { ExternalLink } from "./external-link";

type Props = {
  main: React.ReactNode;
  side: React.ReactNode;
};

export const ItemLayout = ({ main, side }: Props) => (
  <Grid columns={{ initial: "1", md: "minmax(0, 1fr) 360px" }} gap="5">
    <Flex direction="column" gap="4" minWidth="0">
      {main}
    </Flex>
    <Flex direction="column" gap="4">
      {side}
    </Flex>
  </Grid>
);

export type HeaderBadge = { label: string; category?: boolean };
export type HeaderLink = { label: string; href: string };

type HeaderProps = {
  title: string;
  badges: HeaderBadge[];
  links: HeaderLink[];
};

export const ItemHeader = ({ title, badges, links }: HeaderProps) => {
  const attributes = badges.filter((badge) => !badge.category);
  const categories = badges.filter((badge) => badge.category);

  return (
    <Flex direction="column" gap="3">
      <Flex gap="4" justify="between" align="start" wrap="wrap">
        <Flex gap="2" wrap="wrap" align="center">
          {attributes.map((badge) => (
            <Badge
              key={badge.label}
              size="2"
              color="gray"
              variant="surface"
              className="capitalize"
            >
              {badge.label}
            </Badge>
          ))}
        </Flex>
        <Flex gap="2" wrap="wrap" justify="end">
          {categories.map((badge) => (
            <Badge key={badge.label} size="2">
              {badge.label}
            </Badge>
          ))}
        </Flex>
      </Flex>
      <Flex justify="between" align="start" gap="3">
        <Heading as="h2" size="7">
          {title}
        </Heading>
        <Flex gap="4" flexShrink="0" pt="2">
          {links.map((link) => (
            <Button
              key={link.label}
              asChild
              size="1"
              variant="ghost"
              color="gray"
            >
              <ExternalLink href={link.href}>
                {link.label} ↗
              </ExternalLink>
            </Button>
          ))}
        </Flex>
      </Flex>
    </Flex>
  );
};
