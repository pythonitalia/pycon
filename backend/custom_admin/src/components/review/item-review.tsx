import { Button, Callout, Flex } from "@radix-ui/themes";
import type { ReviewItemKind } from "./item-kinds";
import { useReviewItemSuspenseQuery } from "./review.generated";
import type { ScoreOption } from "./types";
import { useReviewArgs } from "./use-review-args";
import { VoteBar } from "./vote-bar";

type Props = {
  itemId: string;
  kind: ReviewItemKind;
  scoreOptions: ScoreOption[];
  canGoBack: boolean;
  onVoted: (message: string) => void;
  onSkip: () => void;
  onBack: () => void;
};

export const ItemReview = ({
  itemId,
  kind,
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

  if (!item) {
    return (
      <Flex direction="column" gap="3" align="start">
        <Callout.Root color="red">
          <Callout.Text>
            This {kind.noun} isn't in this review session.
          </Callout.Text>
        </Callout.Root>
        <Flex gap="3">
          {canGoBack && (
            <Button variant="soft" color="gray" onClick={onBack}>
              ← Previous
            </Button>
          )}
          <Button variant="soft" onClick={onSkip}>
            Go to the next {kind.noun}
          </Button>
        </Flex>
      </Flex>
    );
  }

  return (
    <Flex direction="column" gap="4" style={{ paddingBottom: 140 }}>
      {item.isMine && (
        <Callout.Root color="amber">
          <Callout.Text>This is your {kind.noun}. Press No vote.</Callout.Text>
        </Callout.Root>
      )}
      <kind.Panel item={item} scoreOptions={scoreOptions} />
      <VoteBar
        itemId={item.id}
        itemTitle={kind.title(item)}
        kind={kind}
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
