import { ApolloClient, ApolloProvider, InMemoryCache } from "@apollo/client";
import { Theme } from "@radix-ui/themes";
import { DndProvider } from "react-dnd";
import { HTML5Backend } from "react-dnd-html5-backend";

import clsx from "clsx";
import { ArgsProvider } from "./args";
import { DjangoAdminEditorProvider } from "./django-admin-editor-modal";

type Props = {
  children: React.ReactNode;
  widget?: boolean;
  args?: Record<string, any>;
  appearance?: "inherit" | "light" | "dark";
};

const client = new ApolloClient({
  uri: "/admin/graphql",
  cache: new InMemoryCache({
    // Apollo can't match fragments on an interface without knowing its types.
    possibleTypes: { ReviewItem: ["ReviewProposal", "ReviewGrant"] },
  }),
});

export const Base = ({
  children,
  args = {},
  widget = false,
  appearance,
}: Props) => {
  return (
    <Theme
      appearance={appearance}
      className={clsx({
        "is-widget-theme": widget,
      })}
    >
      <ArgsProvider args={args}>
        <ApolloProvider client={client}>
          <DjangoAdminEditorProvider>
            <DndProvider backend={HTML5Backend}>{children}</DndProvider>
          </DjangoAdminEditorProvider>
        </ApolloProvider>
      </ArgsProvider>
    </Theme>
  );
};
