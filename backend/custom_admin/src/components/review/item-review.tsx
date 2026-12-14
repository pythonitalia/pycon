import { Button, Callout, Flex, Grid } from "@radix-ui/themes";
import { GrantPanel } from "./grant-panel";
import { ProposalPanel } from "./proposal-panel";
import { useReviewItemSuspenseQuery } from "./review.generated";
import { SpeakerCard } from "./speaker-card";
import { useReviewArgs } from "./use-review-args";
import { VoteBar } from "./vote-bar";
import { VotesList } from "./votes-list";

type ScoreOption = { id: string; label: string; numericValue: number };

type Props = {
  itemId: string;
  isGrants: boolean;
  scoreOptions: ScoreOption[];
  canGoBack: boolean;
  onVoted: (message: string) => void;
  onSkip: () => void;
  onBack: () => void;
};

export const ItemReview = ({
  itemId,
  isGrants,
  scoreOptions,
  canGoBack,
  onVoted,
  onSkip,
  onBack,
}: Props) => {
  const { reviewSessionId } = useReviewArgs();
  const {
    data: { reviewItem: item },
  } = useReviewItemSuspenseQuery({
    variables: { reviewSessionId, itemId },
    fetchPolicy: "cache-and-network",
  });
  const noun = isGrants ? "grant" : "proposal";

  if (!item) {
    return (
      <Flex direction="column" gap="3" align="start">
        <Callout.Root color="red">
          <Callout.Text>
            This {noun} isn't in this review session
            {isGrants ? "." : ", or it was cancelled."}
          </Callout.Text>
        </Callout.Root>
        <Flex gap="3">
          {canGoBack && (
            <Button variant="soft" color="gray" onClick={onBack}>
              ← Previous
            </Button>
          )}
          <Button variant="soft" onClick={onSkip}>
            Go to the next {noun}
          </Button>
        </Flex>
      </Flex>
    );
  }

  const itemTitle =
    item.__typename === "ReviewProposal"
      ? (item.title.en ?? item.title.it ?? "")
      : item.__typename === "ReviewGrant"
        ? item.fullName
        : "";

  return (
    <Flex direction="column" gap="4" style={{ paddingBottom: 140 }}>
      {item.isMine && (
        <Callout.Root color="amber">
          <Callout.Text>This is your {noun}. Press No vote.</Callout.Text>
        </Callout.Root>
      )}
      {item.__typename === "ReviewProposal" && (
        <Grid columns={{ initial: "1", md: "minmax(0, 1fr) 360px" }} gap="5">
          <ProposalPanel proposal={item} />
          <Flex direction="column" gap="4">
            <VotesList
              votes={item.votes}
              scoreOptions={scoreOptions}
              rankings={item.rankings}
            />
            <SpeakerCard speaker={item.speaker} />
          </Flex>
        </Grid>
      )}
      {item.__typename === "ReviewGrant" && <GrantPanel grant={item} />}
      <VoteBar
        itemId={item.id}
        itemTitle={itemTitle}
        isGrants={isGrants}
        myVote={item.myVote}
        scoreOptions={scoreOptions}
        canGoBack={canGoBack}
        onVoted={onVoted}
        onSkip={onSkip}
        onBack={onBack}
      />
    </Flex>
  );
};
