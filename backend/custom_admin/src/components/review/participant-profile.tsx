import { Button, Flex, Text } from "@radix-ui/themes";
import { useLayoutEffect, useRef, useState } from "react";
import { ExternalLink } from "./external-link";
import { isEmpty } from "./facts";
import type { ReviewParticipantFieldsFragment } from "./review.generated";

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
  ].filter((social): social is [string, string] => !isEmpty(social[1]));

  return (
    <>
      {participant.bio && <ClampedText text={participant.bio} />}

      {(socialLinks.length > 0 || participant.mastodonHandle) && (
        <Flex gap="3" wrap="wrap" align="center">
          {socialLinks.map(([label, url]) => (
            <ExternalLink key={label} size="2" href={url}>
              {label}
            </ExternalLink>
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

const ClampedText = ({ text }: { text: string }) => {
  const ref = useRef<HTMLParagraphElement>(null);
  const [expanded, setExpanded] = useState(false);
  const [clamped, setClamped] = useState(false);

  useLayoutEffect(() => {
    const element = ref.current;
    if (element && !expanded) {
      setClamped(element.scrollHeight > element.clientHeight);
    }
  }, [expanded]);

  return (
    <Flex direction="column" align="start" gap="1">
      <Text
        ref={ref}
        as="p"
        size="2"
        color="gray"
        className={`whitespace-pre-wrap ${expanded ? "" : "line-clamp-4"}`}
      >
        {text}
      </Text>
      {(clamped || expanded) && (
        <Button
          size="1"
          variant="ghost"
          color="gray"
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? "Show less" : "Show more"}
        </Button>
      )}
    </Flex>
  );
};
