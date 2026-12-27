import { Link } from "@radix-ui/themes";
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
