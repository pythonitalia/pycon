import { Flex, Link, Text } from "@radix-ui/themes";
import type { ReviewParticipantFieldsFragment } from "./review.generated";
import { ClampedText } from "./text-section";

type Props = { participant: ReviewParticipantFieldsFragment };

export const ParticipantProfile = ({ participant }: Props) => {
  const socialLinks = [
    ["Website", participant.website],
    [
      "Twitter",
      participant.twitterHandle &&
        `https://twitter.com/${participant.twitterHandle}`,
    ],
    [
      "Instagram",
      participant.instagramHandle &&
        `https://instagram.com/${participant.instagramHandle}`,
    ],
    ["LinkedIn", participant.linkedinUrl],
    ["Facebook", participant.facebookUrl],
  ].filter((social): social is [string, string] => Boolean(social[1]));

  return (
    <>
      {participant.bio && <ClampedText text={participant.bio} />}

      {(socialLinks.length > 0 || participant.mastodonHandle) && (
        <Flex gap="3" wrap="wrap" align="center">
          {socialLinks.map(([label, url]) => (
            <Link
              key={label}
              size="2"
              href={url}
              target="_blank"
              rel="noreferrer"
            >
              {label}
            </Link>
          ))}
          {participant.mastodonHandle && (
            <Text size="2" color="gray">
              Mastodon: {participant.mastodonHandle}
            </Text>
          )}
        </Flex>
      )}
    </>
  );
};
