import { Flex, Grid } from "@radix-ui/themes";
import type { ComponentType } from "react";
import { ReviewSessionType } from "../../types";
import { GrantPanel } from "./grant-panel";
import { ProposalPanel } from "./proposal-panel";
import type { ReviewItemFieldsFragment } from "./review.generated";
import { SpeakerCard } from "./speaker-card";
import type { ReviewGrantItem, ReviewProposalItem, ScoreOption } from "./types";
import { VotesList } from "./votes-list";

type ItemKind<Item> = {
  noun: string;
  commentPlaceholder: string;
  hasPrivateComment: boolean;
  title: (item: Item) => string;
  Panel: ComponentType<{ item: Item; scoreOptions: ScoreOption[] }>;
};

const proposalKind: ItemKind<ReviewProposalItem> = {
  noun: "proposal",
  commentPlaceholder: "Comment, visible to the other reviewers",
  hasPrivateComment: false,
  title: (proposal) => proposal.title.en ?? proposal.title.it ?? "",
  Panel: ({ item, scoreOptions }) => (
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
  ),
};

const grantKind: ItemKind<ReviewGrantItem> = {
  noun: "grant",
  commentPlaceholder: "Comment, visible to the grants team",
  hasPrivateComment: true,
  title: (grant) => grant.fullName,
  Panel: ({ item }) => <GrantPanel grant={item} />,
};

const ITEM_KINDS = {
  [ReviewSessionType.Proposals]: proposalKind,
  [ReviewSessionType.Grants]: grantKind,
};

export type ReviewItemKind = ItemKind<ReviewItemFieldsFragment>;

// A session only returns items of its own kind, so the item and its kind match.
export const itemKindFor = (sessionType: ReviewSessionType) =>
  ITEM_KINDS[sessionType] as unknown as ReviewItemKind;
