import { AlertDialog, Button, Flex, Text, Tooltip } from "@radix-ui/themes";

import type { Partnership } from "./drag-items";

type Props = {
  partnership: Partnership;
  onSend: (partnership: Partnership) => void;
};

export const InvitationButton = ({ partnership, onSend }: Props) => {
  const { communityName, contactEmails } = partnership;

  if (contactEmails.length === 0) {
    return (
      <Tooltip content={`${communityName} has no contact with an email.`}>
        <Button size="1" variant="soft" disabled>
          Send invitation
        </Button>
      </Tooltip>
    );
  }

  return (
    <AlertDialog.Root>
      <AlertDialog.Trigger>
        <Button size="1" variant="soft">
          Send invitation
        </Button>
      </AlertDialog.Trigger>
      <AlertDialog.Content maxWidth="450px">
        <AlertDialog.Title>
          Send the invitation to {communityName}?
        </AlertDialog.Title>
        <AlertDialog.Description size="2">
          Each contact gets the invitation email, and the card moves to
          Contacted.
        </AlertDialog.Description>
        <Flex direction="column" mt="3">
          {contactEmails.map((email) => (
            <Text key={email} size="2" weight="medium">
              {email}
            </Text>
          ))}
        </Flex>
        <Flex gap="3" mt="4" justify="end">
          <AlertDialog.Cancel>
            <Button variant="soft" color="gray">
              Cancel
            </Button>
          </AlertDialog.Cancel>
          <AlertDialog.Action>
            <Button onClick={() => onSend(partnership)}>Send</Button>
          </AlertDialog.Action>
        </Flex>
      </AlertDialog.Content>
    </AlertDialog.Root>
  );
};
