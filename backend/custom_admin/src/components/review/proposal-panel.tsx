import { Heading, Text } from "@radix-ui/themes";
import { ItemHeader, ItemLayout } from "./item-layout";
import { SpeakerCard } from "./speaker-card";
import { TextSection } from "./text-section";
import type { ReviewProposalItem, ScoreOption } from "./types";
import { VotesList } from "./votes-list";

const LANGUAGES: Record<string, { flag: string; name: string }> = {
  en: { flag: "🇬🇧", name: "English" },
  it: { flag: "🇮🇹", name: "Italiano" },
};

const TYPE_ICONS: Record<string, string> = {
  talk: "🎤",
  tutorial: "🛠️",
  workshop: "🛠️",
  keynote: "⭐",
};

const LANGUAGE_CODES = ["en", "it"] as const;

const titledLanguages = (proposal: ReviewProposalItem) =>
  LANGUAGE_CODES.filter((code) => proposal.title[code]);

export const proposalTitle = (proposal: ReviewProposalItem) =>
  proposal.title[titledLanguages(proposal)[0]] ?? "";

type Props = { item: ReviewProposalItem; scoreOptions: ScoreOption[] };

export const ProposalPanel = ({ item: proposal, scoreOptions }: Props) => {
  const languageVersions = titledLanguages(proposal);
  const [firstLanguage] = languageVersions;

  return (
    <ItemLayout
      main={
        <>
          <ItemHeader
            title={proposalTitle(proposal)}
            badges={[
              {
                label: `${TYPE_ICONS[proposal.type.toLowerCase()] ?? "📄"} ${proposal.type}`,
              },
              { label: `📶 ${proposal.audienceLevel}` },
              { label: `⏱ ${proposal.duration} min` },
              ...proposal.languages.map((code) => ({
                label: `${LANGUAGES[code]?.flag ?? ""} ${LANGUAGES[code]?.name ?? code}`,
              })),
              ...proposal.tags.map((tag) => ({
                label: tag.name,
                category: true,
              })),
            ]}
            links={[
              { label: "Website", href: proposal.websiteUrl },
              { label: "Edit", href: proposal.adminUrl },
            ]}
          />
          {languageVersions.map((code) => (
            <LanguageVersion
              key={code}
              code={code}
              proposal={proposal}
              showLanguage={languageVersions.length > 1}
              showTitle={code !== firstLanguage}
            />
          ))}
          {proposal.notes && (
            <TextSection
              label="Notes from the author"
              text={proposal.notes}
              collapsed
            />
          )}
        </>
      }
      side={
        <>
          <VotesList
            votes={proposal.votes}
            scoreOptions={scoreOptions}
            rankings={proposal.rankings}
          />
          <SpeakerCard speaker={proposal.speaker} />
        </>
      }
    />
  );
};

const LanguageVersion = ({
  code,
  proposal,
  showLanguage,
  showTitle,
}: {
  code: (typeof LANGUAGE_CODES)[number];
  proposal: ReviewProposalItem;
  showLanguage: boolean;
  showTitle: boolean;
}) => (
  <>
    {showLanguage && (
      <Text
        size="1"
        color="gray"
        weight="bold"
        mt={showTitle ? "4" : "0"}
        className="uppercase"
      >
        {LANGUAGES[code].name}
      </Text>
    )}
    {showTitle && (
      <Heading as="h2" size="6">
        {proposal.title[code]}
      </Heading>
    )}
    <TextSection
      label="Elevator pitch"
      html={proposal.elevatorPitchHtml[code]}
    />
    <TextSection label="Abstract" html={proposal.abstractHtml[code]} />
  </>
);
