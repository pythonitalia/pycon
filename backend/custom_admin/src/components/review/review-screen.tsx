import { useApolloClient } from "@apollo/client";
import {
  Box,
  Button,
  Callout,
  Flex,
  Link,
  Spinner,
  Text,
} from "@radix-ui/themes";
import { Suspense, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { TOAST_DURATION_MS } from "./constants";
import { itemKindFor } from "./item-kinds";
import { ItemReview } from "./item-review";
import { useNavActionsSlot } from "./nav";
import {
  NextItemToReviewDocument,
  type NextItemToReviewQuery,
  type NextItemToReviewQueryVariables,
  useReviewScreenSessionSuspenseQuery,
} from "./review.generated";
import { TagFilter } from "./tag-filter";
import { readUrlState, writeUrlState } from "./url-state";
import { useReviewArgs } from "./use-review-args";

export const ReviewScreen = () => (
  <Suspense fallback={<Loading />}>
    <ReviewScreenContent />
  </Suspense>
);

const ReviewScreenContent = () => {
  const { reviewSessionId, itemId, startUrl, shortlistUrl } = useReviewArgs();
  const client = useApolloClient();
  const {
    data: { reviewSession },
  } = useReviewScreenSessionSuspenseQuery({
    variables: { reviewSessionId },
  });
  const kind = itemKindFor(reviewSession.sessionType);

  const navActions = useNavActionsSlot();
  const [initialState] = useState(readUrlState);
  const [excludeTags, setExcludeTags] = useState(initialState.excludeTags);
  const [history, setHistory] = useState<string[]>(
    itemId
      ? [...initialState.seen.filter((id) => id !== itemId), itemId]
      : initialState.seen,
  );
  const [position, setPosition] = useState(itemId ? history.length - 1 : 0);
  const [loadingNext, setLoadingNext] = useState(!itemId);

  const currentId = history[position] ?? null;

  const fetchNext = async (seen: string[]) => {
    setLoadingNext(true);
    const { data } = await client.query<
      NextItemToReviewQuery,
      NextItemToReviewQueryVariables
    >({
      query: NextItemToReviewDocument,
      variables: { reviewSessionId, excludeTags, seen },
      fetchPolicy: "network-only",
    });
    const nextId = data.nextItemToReview;
    const newHistory = nextId ? [...seen, nextId] : seen;
    setHistory(newHistory);
    setPosition(nextId ? newHistory.length - 1 : newHistory.length);
    setLoadingNext(false);
  };

  useEffect(() => {
    if (!itemId) {
      fetchNext(history);
    }
  }, []);

  useEffect(() => {
    writeUrlState({
      startUrl,
      itemId: loadingNext ? itemId : currentId,
      excludeTags,
      seen: [...new Set(history)].filter((id) => id !== currentId),
    });
  }, [currentId, excludeTags, history, loadingNext]);

  const goForward = () => {
    if (position < history.length - 1) {
      setPosition(position + 1);
      return;
    }
    fetchNext(history);
  };

  const goBack = () => setPosition(Math.max(position - 1, 0));

  const [toast, setToast] = useState<string | null>(null);
  useEffect(() => {
    if (!toast) {
      return;
    }
    const timeout = setTimeout(() => setToast(null), TOAST_DURATION_MS);
    return () => clearTimeout(timeout);
  }, [toast]);

  const onVoted = (message: string) => {
    setToast(message);
    goForward();
  };

  if (reviewSession.scoreOptions.length === 0) {
    return (
      <Callout.Root color="amber">
        <Callout.Text>
          This review session has no score options yet. An admin must add them
          in the review session page before anyone can vote.
        </Callout.Text>
      </Callout.Root>
    );
  }

  return (
    <Flex direction="column" gap="4">
      {toast && (
        <Box
          role="status"
          className="fixed left-1/2 top-4 z-50 -translate-x-1/2 rounded-[var(--radius-3)] bg-[var(--color-panel-solid)] shadow-lg"
        >
          <Callout.Root color="green" variant="surface">
            <Callout.Text>✓ {toast}</Callout.Text>
          </Callout.Root>
        </Box>
      )}
      {navActions &&
        reviewSession.tags.length > 0 &&
        createPortal(
          <TagFilter
            tags={reviewSession.tags}
            excluded={excludeTags}
            onChange={setExcludeTags}
          />,
          navActions,
        )}
      {loadingNext && <Loading />}
      {!loadingNext && currentId && (
        <Suspense key={currentId} fallback={<Loading />}>
          <ItemReview
            key={currentId}
            itemId={currentId}
            kind={kind}
            scoreOptions={reviewSession.scoreOptions}
            canGoBack={position > 0}
            onVoted={onVoted}
            onSkip={goForward}
            onBack={goBack}
          />
        </Suspense>
      )}
      {!loadingNext && !currentId && (
        <Flex direction="column" gap="3" align="start">
          <Text size="4" weight="bold">
            You've reviewed everything
          </Text>
          <Flex gap="4">
            {history.length > 0 && (
              <Button variant="soft" color="gray" onClick={goBack}>
                ← Previous
              </Button>
            )}
            {shortlistUrl && (
              <Link href={shortlistUrl}>Go to the Shortlist</Link>
            )}
          </Flex>
        </Flex>
      )}
    </Flex>
  );
};

const Loading = () => (
  <Flex justify="center" py="9">
    <Spinner size="3" />
  </Flex>
);
