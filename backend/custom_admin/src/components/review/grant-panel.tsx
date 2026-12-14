import {
  Badge,
  Box,
  Button,
  Card,
  DataList,
  Flex,
  Grid,
  Heading,
  Separator,
  Text,
} from "@radix-ui/themes";
import { SectionLabel } from "./section";
import type { ReviewGrantItem } from "./types";

type Props = { grant: ReviewGrantItem };

const yesNo = (value: boolean) => (value ? "Yes" : "No");

export const GrantPanel = ({ grant }: Props) => {
  const answers = [
    ["Why do you need a grant?", grant.why],
    ["How do you use Python?", grant.pythonUsage],
    ["Have you been to other events?", grant.beenToOtherEvents],
    ["Community contribution", grant.communityContribution],
    ["Notes", grant.notes],
    ...grant.formAnswers.map((answer) => [answer.label, answer.value]),
  ].filter(([, value]) => value);

  return (
    <Grid columns={{ initial: "1", md: "minmax(0, 1fr) 360px" }} gap="5">
      <Flex direction="column" gap="4">
        <Flex gap="2" wrap="wrap">
          {grant.grantType.map((type) => (
            <Badge key={type} size="2">
              {type}
            </Badge>
          ))}
          {grant.occupation && (
            <Badge size="2" color="gray" variant="surface">
              {grant.occupation}
            </Badge>
          )}
        </Flex>
        <Flex justify="between" align="start" gap="3">
          <Heading as="h2" size="7">
            {grant.fullName}
          </Heading>
          <Button asChild size="1" variant="ghost" color="gray" mt="2">
            <a href={grant.adminUrl} target="_blank" rel="noreferrer">
              Edit ↗
            </a>
          </Button>
        </Flex>
        {answers.map(([label, value]) => (
          <Flex direction="column" gap="3" key={label}>
            <Separator size="4" />
            <Box>
              <SectionLabel>{label}</SectionLabel>
              <Text
                as="p"
                size="3"
                className="max-w-[70ch] whitespace-pre-wrap"
              >
                {value}
              </Text>
            </Box>
          </Flex>
        ))}
      </Flex>
      <Flex direction="column" gap="4">
        <FactsCard title="Applicant">
          <Fact label="Name">{grant.name}</Fact>
          <Fact label="Nationality">{grant.nationality}</Fact>
          <Fact label="Age group">{grant.ageGroup}</Fact>
          <Fact label="Gender">{grant.gender}</Fact>
          <Fact label="Sent a proposal">{yesNo(grant.hasSentProposal)}</Fact>
        </FactsCard>
        <FactsCard title="Travel">
          <Fact label="From">
            {[grant.departureCity, grant.departureCountry]
              .filter(Boolean)
              .join(", ")}
          </Fact>
          <Fact label="Area">{grant.countryType}</Fact>
          <Fact label="Needs visa">{yesNo(grant.needVisa)}</Fact>
          <Fact label="Needs accommodation">
            {yesNo(grant.needAccommodation)}
          </Fact>
          <Fact label="Needs travel funds">
            {yesNo(grant.needsFundsForTravel)}
          </Fact>
        </FactsCard>
        <FactsCard title="Previous grants">
          {grant.previousGrants.length === 0 && (
            <Fact label="Other conferences">None</Fact>
          )}
          {grant.previousGrants.map((previous) => (
            <Fact key={previous.conference} label={previous.conference}>
              {previous.status}
            </Fact>
          ))}
        </FactsCard>
      </Flex>
    </Grid>
  );
};

const FactsCard = ({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) => (
  <Card>
    <Flex direction="column" gap="3">
      <Heading as="h3" size="3">
        {title}
      </Heading>
      <DataList.Root size="2">{children}</DataList.Root>
    </Flex>
  </Card>
);

const Fact = ({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) =>
  children ? (
    <DataList.Item>
      <DataList.Label minWidth="140px">{label}</DataList.Label>
      <DataList.Value>{children}</DataList.Value>
    </DataList.Item>
  ) : null;
