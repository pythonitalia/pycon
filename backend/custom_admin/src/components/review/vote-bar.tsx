import {
  Box,
  Button,
  Callout,
  Flex,
  Strong,
  Text,
  TextArea,
} from "@radix-ui/themes";
import { type ComponentProps, useLayoutEffect, useRef, useState } from "react";
import type { ReviewItemKind } from "./item-kinds";
import {
  type ReviewItemFieldsFragment,
  useVoteMutation,
} from "./review.generated";
import { NO_VOTE_LABEL, scoreColor } from "./scores";
import type { ScoreOption } from "./types";
import { useReviewArgs } from "./use-review-args";

const NO_VOTE = "no-vote";
const COMMENT_BOX_MAX_WIDTH = "480px";

type Props = {
  itemId: string;
  itemTitle: string;
  kind: ReviewItemKind;
  myVote: ReviewItemFieldsFragment["myVote"];
  scoreOptions: ScoreOption[];
  canGoBack: boolean;
  onVoted: (message: string) => void;
  onSkip: () => void;
  onBack: () => void;
};

export const VoteBar = ({
  itemId,
  itemTitle,
  kind,
  myVote,
  scoreOptions,
  canGoBack,
  onVoted,
  onSkip,
  onBack,
}: Props) => {
  const { reviewSessionId } = useReviewArgs();
  const [choice, setChoice] = useState<string | null>(
    myVote ? (myVote.scoreOptionId ?? NO_VOTE) : null,
  );
  const [comment, setComment] = useState(myVote?.comment ?? "");
  const [privateComment, setPrivateComment] = useState(
    myVote?.privateComment ?? "",
  );
  const [error, setError] = useState<string | null>(null);
  const [vote, { loading }] = useVoteMutation();
  const labelOf = (id: string | null) =>
    id === NO_VOTE
      ? "No vote"
      : scoreOptions.find((option) => option.id === id)?.label;
  const savedLabel = myVote ? labelOf(myVote.scoreOptionId ?? NO_VOTE) : null;

  const submit = async () => {
    setError(null);
    try {
      const { data } = await vote({
        variables: {
          input: {
            reviewSessionId,
            itemId,
            scoreOptionId: choice === NO_VOTE ? null : choice,
            comment,
            ...(kind.hasPrivateComment && { privateComment }),
          },
        },
      });
      if (data?.vote.__typename === "NotFound") {
        setError(`This ${kind.noun} or score option no longer exists.`);
        return;
      }
      if (data?.vote.__typename === "VotingClosed") {
        setError("Voting is closed for this session.");
        return;
      }
      onVoted(`Saved ${labelOf(choice)} on “${itemTitle}”`);
    } catch {
      setError("Couldn't save your vote. Try again.");
    }
  };

  return (
    <FixedToBottom>
      <Flex direction="column" gap="2">
        <Flex gap="2" wrap="wrap" justify="between" align="center">
          <Flex gap="2" wrap="wrap">
            {scoreOptions.map((option, index) => (
              <ChoiceButton
                key={option.id}
                color={scoreColor(index, scoreOptions.length)}
                picked={option.id === choice}
                onClick={() => setChoice(option.id)}
              >
                {option.label} ({option.numericValue})
              </ChoiceButton>
            ))}
            <ChoiceButton
              color="gray"
              picked={choice === NO_VOTE}
              onClick={() => setChoice(NO_VOTE)}
              title="Counts as reviewed, not in the score"
            >
              {NO_VOTE_LABEL}
            </ChoiceButton>
          </Flex>
          <Flex gap="2">
            <PreviousButton disabled={!canGoBack || loading} onClick={onBack} />
            <Button
              variant="soft"
              color="gray"
              disabled={loading}
              onClick={onSkip}
            >
              Skip for now
            </Button>
          </Flex>
        </Flex>
        <Flex gap="3" align="center" justify="between" wrap="wrap">
          <Flex gap="3" align="center" flexGrow="1" wrap="wrap">
            <CommentBox
              placeholder={kind.commentPlaceholder}
              value={comment}
              onChange={setComment}
            />
            {kind.hasPrivateComment && (
              <CommentBox
                placeholder="Private comment, only visible to you"
                value={privateComment}
                onChange={setPrivateComment}
              />
            )}
            {savedLabel && (
              <Text size="2" color="gray">
                You voted <Strong>{savedLabel}</Strong>
              </Text>
            )}
          </Flex>
          <Button
            disabled={!choice || loading}
            loading={loading}
            onClick={submit}
          >
            {savedLabel ? "Update vote" : "Vote"} and go to the next
          </Button>
        </Flex>
        {error && (
          <Callout.Root color="red">
            <Callout.Text>{error}</Callout.Text>
          </Callout.Root>
        )}
      </Flex>
    </FixedToBottom>
  );
};

export const PreviousButton = ({
  disabled = false,
  onClick,
}: {
  disabled?: boolean;
  onClick: () => void;
}) => (
  <Button variant="soft" color="gray" disabled={disabled} onClick={onClick}>
    ← Previous
  </Button>
);

const ChoiceButton = ({
  color,
  picked,
  onClick,
  title,
  children,
}: {
  color: ComponentProps<typeof Button>["color"];
  picked: boolean;
  onClick: () => void;
  title?: string;
  children: React.ReactNode;
}) => (
  <Button
    size="2"
    color={color}
    variant={picked ? "solid" : "soft"}
    aria-pressed={picked}
    onClick={onClick}
    title={title}
  >
    <span aria-hidden className={picked ? "" : "invisible"}>
      ✓
    </span>
    {children}
  </Button>
);

const FixedToBottom = ({ children }: { children: React.ReactNode }) => {
  const barRef = useRef<HTMLDivElement>(null);
  const [height, setHeight] = useState(0);

  useLayoutEffect(() => {
    const bar = barRef.current;
    if (!bar) {
      return;
    }
    const observer = new ResizeObserver(() => setHeight(bar.offsetHeight));
    observer.observe(bar);
    return () => observer.disconnect();
  }, []);

  return (
    <>
      <div aria-hidden style={{ height }} />
      <Box
        ref={barRef}
        className="fixed inset-x-0 bottom-0 z-20 border-t border-[var(--gray-a5)] px-10 py-3 shadow-lg"
        style={{ backgroundColor: "var(--color-panel-solid)" }}
      >
        {children}
      </Box>
    </>
  );
};

const CommentBox = ({
  placeholder,
  value,
  onChange,
}: {
  placeholder: string;
  value: string;
  onChange: (value: string) => void;
}) => (
  <Box flexGrow="1" minWidth="200px" maxWidth={COMMENT_BOX_MAX_WIDTH}>
    <TextArea
      rows={1}
      placeholder={placeholder}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="[&_textarea]:max-h-40 [&_textarea]:[field-sizing:content]"
      style={{ minHeight: "var(--space-6)" }}
    />
  </Box>
);
