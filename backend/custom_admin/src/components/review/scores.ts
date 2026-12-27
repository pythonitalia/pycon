const SCORE_COLORS = ["green", "lime", "amber", "orange", "red"] as const;

export const scoreColor = (index: number, total: number) =>
  SCORE_COLORS[
    total < 2
      ? 0
      : Math.round((index / (total - 1)) * (SCORE_COLORS.length - 1))
  ];

export const NO_VOTE_LABEL = "⊘ No vote";

export const scoreLabel = (label: string | null, value: number | null) =>
  label === null ? NO_VOTE_LABEL : `${label} (${value})`;
