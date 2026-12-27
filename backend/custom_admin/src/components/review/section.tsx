import { Text } from "@radix-ui/themes";

export const SectionLabel = ({
  children,
  inline = false,
}: {
  children: React.ReactNode;
  inline?: boolean;
}) => (
  <Text
    as={inline ? "span" : "p"}
    size="1"
    weight="bold"
    color="gray"
    mb={inline ? undefined : "1"}
    className="uppercase tracking-wider"
  >
    {children}
  </Text>
);
