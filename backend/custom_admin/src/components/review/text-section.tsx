import { Box, Button, Flex, Separator, Text } from "@radix-ui/themes";
import { useLayoutEffect, useRef, useState } from "react";
import { CLAMPED_TEXT_LINES } from "./constants";
import { Disclosure, SectionLabel } from "./section";

type Props = {
  label: string;
  collapsed?: boolean;
} & ({ html: string | null } | { text: string | null });

export const TextSection = ({ label, collapsed = false, ...body }: Props) => {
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

export const ClampedText = ({ text }: { text: string }) => {
  const ref = useRef<HTMLParagraphElement>(null);
  const [expanded, setExpanded] = useState(false);
  const [clamped, setClamped] = useState(false);

  useLayoutEffect(() => {
    const element = ref.current;
    if (element && !expanded) {
      setClamped(element.scrollHeight > element.clientHeight);
    }
  }, [expanded]);

  return (
    <Flex direction="column" align="start" gap="1">
      <Text
        ref={ref}
        as="p"
        size="2"
        color="gray"
        className={`whitespace-pre-wrap ${expanded ? "" : `line-clamp-${CLAMPED_TEXT_LINES}`}`}
      >
        {text}
      </Text>
      {(clamped || expanded) && (
        <Button
          size="1"
          variant="ghost"
          color="gray"
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? "Show less" : "Show more"}
        </Button>
      )}
    </Flex>
  );
};
