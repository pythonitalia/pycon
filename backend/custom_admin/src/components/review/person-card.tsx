import { Avatar, Button, Flex, Heading, Text } from "@radix-ui/themes";
import { CollapsibleCard } from "./collapsible-card";
import { ExternalLink } from "./external-link";

type Props = {
  name: string;
  details: (string | null)[];
  avatar?: { photoUrl: string | null };
  editUrl?: string | null;
  children: React.ReactNode;
};

export const PersonCard = ({
  name,
  details,
  avatar,
  editUrl,
  children,
}: Props) => {
  const subtitle = details.filter(Boolean).join(" · ");

  return (
    <CollapsibleCard
      summary={
        <Flex gap="3" align="center" justify="between" width="100%">
          <Flex gap="3" align="center">
            {avatar && (
              <Avatar
                size="4"
                radius="full"
                src={avatar.photoUrl ?? undefined}
                fallback={name.slice(0, 1)}
              />
            )}
            <Flex direction="column">
              <Heading as="h3" size="3">
                {name}
              </Heading>
              {subtitle && (
                <Text size="1" color="gray">
                  {subtitle}
                </Text>
              )}
            </Flex>
          </Flex>
          {editUrl && (
            <Button asChild size="1" variant="ghost" color="gray">
              <ExternalLink href={editUrl}>Edit ↗</ExternalLink>
            </Button>
          )}
        </Flex>
      }
    >
      {children}
    </CollapsibleCard>
  );
};
