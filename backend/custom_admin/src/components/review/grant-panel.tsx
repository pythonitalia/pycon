import { Separator } from "@radix-ui/themes";
import { FactList, FactsCard, isEmpty, yesNo } from "./facts";
import { ItemHeader, ItemLayout } from "./item-layout";
import { ParticipantProfile } from "./participant-profile";
import { PersonCard } from "./person-card";
import { RelatedList } from "./related-list";
import { TextSection } from "./text-section";
import type { ReviewGrantItem } from "./types";

type Props = { item: ReviewGrantItem };

export const GrantPanel = ({ item: grant }: Props) => {
  const answers = [
    ["Why do you need a grant?", grant.why],
    ["How do you use Python?", grant.pythonUsage],
    ["Have you been to other events?", grant.beenToOtherEvents],
    ["Community contribution", grant.communityContribution],
    ...grant.formAnswers.map((answer) => [answer.label, answer.value]),
  ].filter(([, value]) => !isEmpty(value));

  return (
    <ItemLayout
      main={
        <>
          <ItemHeader
            title={grant.fullName}
            badges={[
              ...(grant.occupation ? [{ label: grant.occupation }] : []),
              ...grant.grantType.map((type) => ({
                label: type,
                category: true,
              })),
            ]}
            links={[{ label: "Edit", href: grant.adminUrl }]}
          />
          {answers.map(([label, value]) => (
            <TextSection key={label} label={label} text={value} />
          ))}
          {grant.notes && (
            <TextSection label="Notes" text={grant.notes} collapsed />
          )}
        </>
      }
      side={
        <>
          <PersonCard
            name={grant.fullName}
            details={[grant.nationality, grant.gender, grant.ageGroup]}
            avatar={{ photoUrl: grant.participant?.photoUrl ?? null }}
            editUrl={grant.participant?.adminUrl}
          >
            {grant.participant && (
              <>
                <ParticipantProfile participant={grant.participant} />
                <Separator size="4" />
              </>
            )}
            <FactList
              facts={[
                ["Preferred name", grant.name],
                ["Sent a proposal", yesNo(grant.hasSentProposal)],
              ]}
            />
            <Separator size="4" />
            <RelatedList
              label="Previous grants"
              items={grant.previousGrants.map((previous) => ({
                key: previous.adminUrl,
                title: `${previous.conference}: ${previous.status}`,
                href: previous.adminUrl,
                newTab: true,
              }))}
              empty="No grants at other conferences."
            />
          </PersonCard>
          <FactsCard
            title="Travel"
            facts={[
              [
                "From",
                [grant.departureCity, grant.departureCountry]
                  .filter(Boolean)
                  .join(", "),
              ],
              ["Area", grant.countryType],
              ["Needs visa", yesNo(grant.needVisa)],
              ["Needs accommodation", yesNo(grant.needAccommodation)],
              ["Needs travel funds", yesNo(grant.needsFundsForTravel)],
            ]}
          />
        </>
      }
    />
  );
};
