import {
  Avatar,
  Button,
  Flex,
  Heading,
  Separator,
  Text,
} from "@radix-ui/themes";
import { CollapsibleCard } from "./collapsible-card";
import { ExternalLink } from "./external-link";
import { ParticipantProfile } from "./participant-profile";
import type { ReviewParticipantFieldsFragment } from "./review.generated";

type Props = {
  name: string;
  details: (string | null)[];
  participant: ReviewParticipantFieldsFragment | null;
  children: React.ReactNode;
};

export const PersonCard = ({ name, details, participant, children }: Props) => {
  const subtitle = details.filter(Boolean).join(" · ");

  return (
    <CollapsibleCard
      summary={
        <Flex gap="3" align="center" justify="between" width="100%">
          <Flex gap="3" align="center">
            <Avatar
              size="4"
              radius="full"
              src={participant?.photoUrl ?? undefined}
              fallback={name.slice(0, 1)}
            />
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
          {participant?.adminUrl && (
            <Button asChild size="1" variant="ghost" color="gray">
              <ExternalLink href={participant.adminUrl}>Edit ↗</ExternalLink>
            </Button>
          )}
        </Flex>
      }
    >
      {participant && (
        <>
          <ParticipantProfile participant={participant} />
          <Separator size="4" />
        </>
      )}
      {children}
    </CollapsibleCard>
  );
};
