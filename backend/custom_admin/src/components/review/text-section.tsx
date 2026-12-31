import { Box, Separator, Text } from "@radix-ui/themes";
import { Disclosure } from "./disclosure";
import { isEmpty } from "./facts";
import { SectionLabel } from "./section";

type Props = {
  label: string;
  collapsed?: boolean;
} & ({ html: string | null } | { text: string | null });

export const TextSection = ({ label, collapsed = false, ...body }: Props) => {
  if (isEmpty("html" in body ? body.html : body.text)) {
    return null;
  }

  const content =
    "html" in body ? (
      <Text
        as="div"
        size="3"
        className="max-w-[70ch] [&_a]:underline [&_ol]:list-decimal [&_ol]:pl-5 [&_ul]:list-disc [&_ul]:pl-5"
        dangerouslySetInnerHTML={{ __html: body.html ?? "" }}
      />
    ) : (
      <Text as="p" size="3" className="max-w-[70ch] whitespace-pre-wrap">
        {body.text}
      </Text>
    );

  return (
    <>
      <Separator size="4" />
      {collapsed ? (
        <Disclosure summary={<SectionLabel inline>{label}</SectionLabel>}>
          <Box mt="2">{content}</Box>
        </Disclosure>
      ) : (
        <Box>
          <SectionLabel>{label}</SectionLabel>
          {content}
        </Box>
      )}
    </>
  );
};
