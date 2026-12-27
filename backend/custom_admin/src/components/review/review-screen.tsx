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
import { Suspense, useCallback, useEffect, useState } from "react";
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
  const {
    data: { reviewSession },
  } = useReviewScreenSessionSuspenseQuery({
    variables: { reviewSessionId },
  });
  const kind = itemKindFor(reviewSession.sessionType);

  const navActions = useNavActionsSlot();
  const [initialState] = useState(readUrlState);
  const [excludeTags, setExcludeTags] = useState(initialState.excludeTags);
  const { toast, showToast } = useToast();
  const {
    history,
    position,
    currentId,
    loadingNext,
    canGoBack,
    goForward,
    goBack,
  } = useReviewHistory({
    reviewSessionId,
    itemId,
    excludeTags,
    initialSeen: initialState.seen,
  });

  useUrlStateSync({
    startUrl,
    itemId,
    currentId,
    excludeTags,
    history,
    position,
    loadingNext,
  });

  const onVoted = (message: string) => {
    showToast(message);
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
            canGoBack={canGoBack}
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

function useToast() {
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const timeout = setTimeout(() => setToast(null), TOAST_DURATION_MS);
    return () => clearTimeout(timeout);
  }, [toast]);

  const showToast = useCallback((message: string) => setToast(message), []);

  return { toast, showToast };
}

function useReviewHistory({
  reviewSessionId,
  itemId,
  excludeTags,
  initialSeen,
}: {
  reviewSessionId: string;
  itemId: string | null;
  excludeTags: string[];
  initialSeen: string[];
}) {
  const client = useApolloClient();
  const [history, setHistory] = useState<string[]>(() =>
    itemId ? [...initialSeen, itemId] : initialSeen,
  );
  const [position, setPosition] = useState(itemId ? initialSeen.length : 0);
  const [loadingNext, setLoadingNext] = useState(!itemId);

  const currentId = history[position] ?? null;

  const fetchNext = useCallback(
    async (seen: string[]) => {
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
    },
    [client, reviewSessionId, excludeTags],
  );

  useEffect(() => {
    if (!itemId) {
      fetchNext(history);
    }
  }, []);

  const goForward = useCallback(() => {
    if (position < history.length - 1) {
      setPosition(position + 1);
      return;
    }
    fetchNext(history);
  }, [position, history, fetchNext]);

  const goBack = useCallback(
    () => setPosition(Math.max(position - 1, 0)),
    [position],
  );

  return {
    history,
    position,
    currentId,
    loadingNext,
    canGoBack: position > 0,
    goForward,
    goBack,
  };
}

function useUrlStateSync({
  startUrl,
  itemId,
  currentId,
  excludeTags,
  history,
  position,
  loadingNext,
}: {
  startUrl: string;
  itemId: string | null;
  currentId: string | null;
  excludeTags: string[];
  history: string[];
  position: number;
  loadingNext: boolean;
}) {
  useEffect(() => {
    writeUrlState({
      startUrl,
      itemId: loadingNext ? itemId : currentId,
      excludeTags,
      seen: history.slice(0, position),
    });
  }, [startUrl, itemId, currentId, excludeTags, history, position, loadingNext]);
}

const Loading = () => (
  <Flex justify="center" py="9">
    <Spinner size="3" />
  </Flex>
);
