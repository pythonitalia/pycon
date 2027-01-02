import { ApolloError } from "@apollo/client";
import {
  Button,
  Heading,
  Page,
  Section,
  Spacer,
  Text,
  VerticalStack,
} from "@python-italia/pycon-styleguide";
import type { GetServerSideProps } from "next";
import { useEffect } from "react";
import { FormattedMessage } from "react-intl";

import { useRouter } from "next/router";

import { addApolloState, getApolloClient } from "~/apollo/client";
import { isUserLoggedOut } from "~/apollo/create-client";
import { Alert } from "~/components/alert";
import { createHref } from "~/components/link";
import { setLoginState } from "~/components/profile/hooks";
import { prefetchSharedQueries } from "~/helpers/prefetch";
import { useCurrentLanguage } from "~/locale/context";
import {
  queryCoSpeakerInvitation,
  useAcceptCoSpeakerInvitationMutation,
  useCoSpeakerInvitationQuery,
} from "~/types";

type Props = {
  loggedOut: boolean;
};

const CoSpeakerInvitationPage = ({ loggedOut }: Props) => {
  const language = useCurrentLanguage();
  const router = useRouter();
  const submissionId = router.query.id as string;
  const { data } = useCoSpeakerInvitationQuery({
    variables: { submissionId, language },
    skip: loggedOut,
  });
  const [acceptInvitation, { loading, data: acceptData }] =
    useAcceptCoSpeakerInvitationMutation({
      variables: { submissionId, language },
    });

  useEffect(() => {
    if (loggedOut) {
      // The login page sends users who look logged in straight back to `next`.
      setLoginState(false);
      router.replace(
        `/login?next=${encodeURIComponent(
          `/submission/${submissionId}/co-speaker-invitation`,
        )}`,
      );
    }
  }, [loggedOut]);

  if (loggedOut) {
    return null;
  }

  const invitation = data?.coSpeakerInvitation;

  if (!invitation) {
    return (
      <Page endSeparator={false}>
        <Section>
          <Heading size={1}>
            <FormattedMessage id="coSpeakerInvitation.notFound.title" />
          </Heading>
          <Spacer size="medium" />
          <Text>
            <FormattedMessage id="coSpeakerInvitation.notFound.description" />
          </Text>
        </Section>
      </Page>
    );
  }

  return (
    <Page endSeparator={false}>
      <Section>
        <Heading size={1}>
          <FormattedMessage id="coSpeakerInvitation.title" />
        </Heading>
        <Spacer size="medium" />
        <Text>
          <FormattedMessage
            id="coSpeakerInvitation.description"
            values={{
              speakerName: <strong>{invitation.speakerName}</strong>,
              proposalTitle: <strong>{invitation.title}</strong>,
            }}
          />
        </Text>
        <Spacer size="medium" />

        {invitation.accepted ? (
          <VerticalStack gap="medium" alignItems="start">
            <Alert variant="success">
              <FormattedMessage id="coSpeakerInvitation.accepted" />
            </Alert>
            <Button
              variant="secondary"
              href={createHref({
                path: `/submission/${invitation.id}`,
                locale: language,
              })}
            >
              <FormattedMessage id="coSpeakerInvitation.viewProposal" />
            </Button>
          </VerticalStack>
        ) : (
          <VerticalStack gap="medium" alignItems="start">
            <Text>
              <FormattedMessage id="coSpeakerInvitation.acceptDescription" />
            </Text>
            <Button
              variant="secondary"
              onClick={() => acceptInvitation()}
              disabled={loading}
            >
              <FormattedMessage id="coSpeakerInvitation.accept" />
            </Button>
            {acceptData?.acceptCoSpeakerInvitation.__typename ===
              "CoSpeakerInvitationNotFound" && (
              <Alert variant="alert">
                <FormattedMessage id="coSpeakerInvitation.notFound.description" />
              </Alert>
            )}
          </VerticalStack>
        )}
      </Section>
    </Page>
  );
};

export const getServerSideProps: GetServerSideProps<Props> = async ({
  req,
  params,
  locale,
}) => {
  const client = getApolloClient(null, req.cookies);
  const submissionId = params?.id as string;
  let loggedOut = !req.cookies.pythonitalia_sessionid;

  try {
    await Promise.all([
      prefetchSharedQueries(client, locale),
      loggedOut
        ? null
        : queryCoSpeakerInvitation(client, { submissionId, language: locale }),
    ]);
  } catch (e) {
    if (!(e instanceof ApolloError && isUserLoggedOut(e.graphQLErrors))) {
      throw e;
    }
    loggedOut = true;
  }

  return addApolloState(client, { props: { loggedOut } }, null);
};

export default CoSpeakerInvitationPage;
