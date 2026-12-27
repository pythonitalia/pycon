import { Separator } from "@radix-ui/themes";
import { ExternalLink } from "./external-link";
import { FactList } from "./facts";
import { PersonCard } from "./person-card";
import { RelatedList } from "./related-list";
import type { ReviewProposalItem } from "./types";
import { itemUrlKeepingState } from "./url-state";
import { useReviewArgs } from "./use-review-args";

type Props = { speaker: ReviewProposalItem["speaker"] };

export const SpeakerCard = ({ speaker }: Props) => {
  const { startUrl } = useReviewArgs();

  return (
    <PersonCard
      name={speaker.fullName}
      details={[speaker.gender, speaker.country]}
      participant={speaker.participant}
    >
      <FactList
        facts={[
          ["Speaking experience", speaker.speakerLevel],
          [
            "Previous talk",
            speaker.previousTalkVideo && (
              <ExternalLink href={speaker.previousTalkVideo}>
                Watch video
              </ExternalLink>
            ),
          ],
          [
            "Grant",
            speaker.grant ? (
              <ExternalLink href={speaker.grant.adminUrl}>
                {speaker.grant.status}
              </ExternalLink>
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
          href: itemUrlKeepingState(startUrl, other.id),
        }))}
        empty="No other proposals."
      />
    </PersonCard>
  );
};
