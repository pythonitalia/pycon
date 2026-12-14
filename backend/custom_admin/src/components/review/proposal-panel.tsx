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

type Props = { item: ReviewProposalItem; scoreOptions: ScoreOption[] };

export const ProposalPanel = ({ item: proposal, scoreOptions }: Props) => {
  const languageVersions = (["en", "it"] as const).filter(
    (code) => proposal.title[code] !== null,
  );
  const [firstLanguage] = languageVersions;

  return (
    <ItemLayout
      main={
        <>
          <ItemHeader
            title={proposal.title[firstLanguage] ?? ""}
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
  code: "en" | "it";
  proposal: ReviewProposalItem;
  showLanguage: boolean;
  showTitle: boolean;
}) => (
  <>
    {showLanguage && (
      <Text size="1" color="gray" weight="bold" mt={showTitle ? "4" : "0"}>
        {code === "en" ? "ENGLISH" : "ITALIANO"}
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
