import type { ReviewItemFieldsFragment } from "./review.generated";

export type ReviewProposalItem = Extract<
  ReviewItemFieldsFragment,
  { __typename: "ReviewProposal" }
>;

export type ReviewGrantItem = Extract<
  ReviewItemFieldsFragment,
  { __typename: "ReviewGrant" }
>;

export type ScoreOption = { id: string; label: string; numericValue: number };
