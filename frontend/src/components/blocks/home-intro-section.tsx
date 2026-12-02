import {
  Heading,
  LayoutContent,
  Section,
  Spacer,
  Text,
} from "@python-italia/pycon-styleguide";

type Props = {
  pretitle: string;
  title: string;
  subtitle: string;
};
export const HomeIntroSection = ({ pretitle, title, subtitle }: Props) => {
  return (
    <Section background="coral" spacingSize="xl" illustration="snakeLongNeck">
      <Text uppercase size={1} weight="strong">
        {pretitle}
      </Text>
      <Spacer size="xl" />

      <Heading size="display1">{title}</Heading>

      {subtitle && (
        <>
          <Spacer size="xl" />
          <Heading size={2}>{subtitle}</Heading>
        </>
      )}

      <LayoutContent showFrom="desktop">
        <Spacer size="xl" />
      </LayoutContent>
    </Section>
  );
};
