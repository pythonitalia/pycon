import { type ApolloClient, useApolloClient } from "@apollo/client";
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
    revisiting,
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
        <>
          {revisiting && (
            <Callout.Root color="blue">
              <Callout.Text>
                No new {kind.noun}s left. This is one you skipped.
              </Callout.Text>
            </Callout.Root>
          )}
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
        </>
      )}
      {!loadingNext && !currentId && (
        <Flex direction="column" gap="3" align="start">
          <Text size="4" weight="bold">
            You've reviewed everything
          </Text>
          {excludeTags.length > 0 && (
            <Text size="2" color="gray">
              This doesn't count {kind.noun}s with the tags you hide.
            </Text>
          )}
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
  const [revisiting, setRevisiting] = useState(false);

  const currentId = history[position] ?? null;

  const fetchNext = useCallback(
    async (seen: string[]) => {
      setLoadingNext(true);
      const queryNext = (ignored: string[]) =>
        queryNextItemId(client, {
          reviewSessionId,
          excludeTags,
          seen: ignored,
        });
      const newId = await queryNext(seen);
      const skippedId = !newId && seen.length > 0 ? await queryNext([]) : null;
      const nextId = newId ?? skippedId;
      const newHistory = nextId
        ? [...seen.filter((id) => id !== nextId), nextId]
        : seen;
      setHistory(newHistory);
      setPosition(nextId ? newHistory.length - 1 : newHistory.length);
      setRevisiting(skippedId !== null);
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
    fetchNext(history.slice(0, position + 1));
  }, [position, history, fetchNext]);

  const goBack = useCallback(() => {
    setRevisiting(false);
    setPosition(Math.max(position - 1, 0));
  }, [position]);

  return {
    history,
    position,
    currentId,
    loadingNext,
    revisiting,
    canGoBack: position > 0,
    goForward,
    goBack,
  };
}

async function queryNextItemId(
  client: ApolloClient<object>,
  variables: NextItemToReviewQueryVariables,
) {
  const { data } = await client.query<
    NextItemToReviewQuery,
    NextItemToReviewQueryVariables
  >({
    query: NextItemToReviewDocument,
    variables,
    fetchPolicy: "network-only",
  });
  return data.nextItemToReview;
}

function useUrlStateSync({
  startUrl,
  currentId,
  excludeTags,
  history,
  position,
  loadingNext,
}: {
  startUrl: string;
  currentId: string | null;
  excludeTags: string[];
  history: string[];
  position: number;
  loadingNext: boolean;
}) {
  useEffect(() => {
    // History still holds the previous item until the next one arrives.
    if (loadingNext) {
      return;
    }
    writeUrlState({
      startUrl,
      itemId: currentId,
      excludeTags,
      seen: history.slice(0, position),
    });
  }, [startUrl, currentId, excludeTags, history, position, loadingNext]);
}

const Loading = () => (
  <Flex justify="center" py="9">
    <Spinner size="3" />
  </Flex>
);
