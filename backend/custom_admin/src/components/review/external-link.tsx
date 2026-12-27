import { Button, Link } from "@radix-ui/themes";
import type { ComponentProps } from "react";

type Props = ComponentProps<typeof Link> & {
  href: string;
  children: React.ReactNode;
};

export const ExternalLink = ({ href, children, ...props }: Props) => (
  <Link href={href} target="_blank" rel="noreferrer" {...props}>
    {children}
  </Link>
);

export const ExternalLinkButton = ({
  href,
  children,
}: {
  href: string;
  children: React.ReactNode;
}) => (
  <Button asChild size="1" variant="ghost" color="gray">
    <ExternalLink href={href}>{children} ↗</ExternalLink>
  </Button>
);
