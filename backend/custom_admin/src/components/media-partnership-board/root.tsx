import { Flex, Spinner } from "@radix-ui/themes";
import { Suspense } from "react";
import { Base } from "../shared/base";
import { DjangoAdminLayout } from "../shared/django-admin-layout";
import { useAdminTheme } from "../shared/use-admin-theme";
import { Board } from "./board";

type Props = {
  conferenceId: string;
  breadcrumbs: string;
};

export const MediaPartnershipBoardRoot = ({
  conferenceId,
  breadcrumbs,
}: Props) => {
  const appearance = useAdminTheme();

  return (
    <Base appearance={appearance} args={{ conferenceId, breadcrumbs }}>
      <DjangoAdminLayout>
        <Suspense
          fallback={
            <Flex
              align="center"
              justify="center"
              width="100%"
              height="100%"
              position="absolute"
              top="0"
              left="0"
            >
              <Spinner size="3" />
            </Flex>
          }
        >
          <Board />
        </Suspense>
      </DjangoAdminLayout>
    </Base>
  );
};
