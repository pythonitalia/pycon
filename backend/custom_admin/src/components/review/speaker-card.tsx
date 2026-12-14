import { Flex, Link, Separator, Text } from "@radix-ui/themes";
import { FactList } from "./facts";
import { PersonCard } from "./person-card";
import { RelatedList } from "./related-list";
import { ClampedText } from "./text-section";
import type { ReviewProposalItem } from "./types";
import { itemUrl } from "./url-state";
import { useReviewArgs } from "./use-review-args";

type Props = { speaker: ReviewProposalItem["speaker"] };

export const SpeakerCard = ({ speaker }: Props) => {
  const { startUrl } = useReviewArgs();
  const socialLinks = [
    ["Website", speaker.website],
    [
      "Twitter",
      speaker.twitterHandle && `https://twitter.com/${speaker.twitterHandle}`,
    ],
    [
      "Instagram",
      speaker.instagramHandle &&
        `https://instagram.com/${speaker.instagramHandle}`,
    ],
    ["LinkedIn", speaker.linkedinUrl],
    ["Facebook", speaker.facebookUrl],
  ].filter((social): social is [string, string] => Boolean(social[1]));

  return (
    <PersonCard
      name={speaker.fullName}
      details={[speaker.gender, speaker.country]}
      avatar={{ photoUrl: speaker.photoUrl ?? null }}
      editUrl={speaker.participantAdminUrl}
    >
      {speaker.bio && <ClampedText text={speaker.bio} />}

      {(socialLinks.length > 0 || speaker.mastodonHandle) && (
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
          {speaker.mastodonHandle && (
            <Text size="2" color="gray">
              Mastodon: {speaker.mastodonHandle}
            </Text>
          )}
        </Flex>
      )}

      <Separator size="4" />
      <FactList
        facts={[
          ["Speaking experience", speaker.speakerLevel],
          [
            "Previous talk",
            speaker.previousTalkVideo && (
              <Link
                href={speaker.previousTalkVideo}
                target="_blank"
                rel="noreferrer"
              >
                Watch video
              </Link>
            ),
          ],
          [
            "Grant",
            speaker.grant ? (
              <Link
                href={speaker.grant.adminUrl}
                target="_blank"
                rel="noreferrer"
              >
                {speaker.grant.status}
              </Link>
            ) : (
              "Not requested"
            ),
          ],
        ]}
      />

      <Separator size="4" />
      <RelatedList
        label={`Proposals sent · ${
          speaker.maxProposals
            ? `${speaker.proposalsCount} of ${speaker.maxProposals}`
            : speaker.proposalsCount
        }`}
        items={speaker.otherProposals.map((other) => ({
          key: other.id,
          title: other.title,
          href: itemUrl(startUrl, other.id),
        }))}
        empty="No other proposals."
      />
    </PersonCard>
  );
};
