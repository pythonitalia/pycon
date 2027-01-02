import type { ApolloCache, ApolloError } from "@apollo/client";
import {
  Button,
  Checkbox,
  Grid,
  HorizontalStack,
  Link,
  Spacer,
  Text,
} from "@python-italia/pycon-styleguide";
import type React from "react";
import { useEffect } from "react";
import { FormattedMessage } from "react-intl";
import { useFormState } from "react-use-form-state";

import { useCurrentLanguage } from "~/locale/context";
import {
  type MultiLingualInput as MultiLingualInputType,
  ParticipantDataDocument,
  type ParticipantDataQuery,
  type SendSubmissionMutation,
  type UpdateSubmissionMutation,
  useCfpFormQuery,
  useParticipantDataQuery,
} from "~/types";

import { createHref } from "../link";
import {
  type ParticipantFormFields,
  PublicProfileCard,
} from "../public-profile-card";
import { AboutYouSection } from "./about-you-section";
import {
  type AvailabilityChoice,
  AvailabilitySection,
  type SpeakerAvailabilities,
  getAvailabilitySlotKeys,
  normalizeSpeakerAvailabilities,
  updateSpeakerAvailability,
} from "./availability-section";
import { MaterialsSection } from "./materials-section";
import { ProposalSection } from "./proposal-section";

export type GetErrorsKey =
  | "validationTitle"
  | "validationAbstract"
  | "validationTopic"
  | "validationLanguages"
  | "validationType"
  | "validationDuration"
  | "validationElevatorPitch"
  | "validationNotes"
  | "validationAudienceLevel"
  | "validationSpeakerLevel"
  | "validationPreviousTalkVideo"
  | "validationShortSocialSummary"
  | "validationSpeakerBio"
  | "validationSpeakerWebsite"
  | "validationSpeakerPhoto"
  | "validationSpeakerTwitterHandle"
  | "validationSpeakerInstagramHandle"
  | "validationSpeakerLinkedinUrl"
  | "validationSpeakerFacebookUrl"
  | "validationSpeakerMastodonHandle"
  | "validationMaterials"
  | "nonFieldErrors";

export type CfpFormFields = ParticipantFormFields & {
  type: string;
  title: { it?: string; en?: string };
  elevatorPitch: { it?: string; en?: string };
  length: string;
  audienceLevel: string;
  abstract: { it?: string; en?: string };
  notes: string;
  topic: string;
  languages: string[];
  speakerLevel: string;
  previousTalkVideo: string;
  shortSocialSummary: string;
  acceptedPrivacyPolicy: boolean;
  speakerAvailabilities: SpeakerAvailabilities;
  materials: any[];
  doNotRecord: boolean;
};

export type SubmissionStructure = {
  id: string;
  type: { id: string };
  status: string;
  title: string;
  elevatorPitch: string;
  abstract: string;
  multilingualTitle: { it: string; en: string };
  multilingualElevatorPitch: { it: string; en: string };
  multilingualAbstract: { it: string; en: string };
  topic: { id: string } | null;
  duration: { id: string };
  audienceLevel: { id: string };
  languages: { code: string }[];
  notes: string;
  previousTalkVideo: string;
  speakerLevel: string;
  shortSocialSummary: string;
  materials: {
    id: string;
    name: string;
    url: string;
    fileId: string;
    fileUrl: string;
    fileMimeType: string;
  }[];
  doNotRecord: boolean;
};

type Props = {
  onSubmit: (input: CfpFormFields) => void;
  submission?: SubmissionStructure | null;
  conferenceCode: string;
  loading: boolean;
  error: ApolloError | undefined;
  data: SendSubmissionMutation | UpdateSubmissionMutation;
};

const filterOutInactiveLanguages = (
  value: MultiLingualInputType,
  languages: string[],
): MultiLingualInputType => {
  return Object.entries(value).reduce((newDict, [key, value]) => {
    if (!languages.includes(key)) {
      return newDict;
    }

    newDict[key] = value;
    return newDict;
  }, {});
};

export const updateParticipantAvailabilitiesCache = (
  cache: ApolloCache<unknown>,
  conference: string,
  speakerAvailabilities: SpeakerAvailabilities,
) => {
  const participantQuery = cache.readQuery<ParticipantDataQuery>({
    query: ParticipantDataDocument,
    variables: { conference },
  });

  if (!participantQuery?.me?.participant) {
    return;
  }

  cache.writeQuery<ParticipantDataQuery>({
    query: ParticipantDataDocument,
    variables: { conference },
    data: {
      me: {
        ...participantQuery.me,
        participant: {
          ...participantQuery.me.participant,
          speakerAvailabilities,
        },
      },
    },
  });
};

export const CfpForm = ({
  onSubmit,
  conferenceCode,
  submission,
  loading: submissionLoading,
  error: submissionError,
  data: submissionData,
}: Props) => {
  const language = useCurrentLanguage();
  const [formState, formOptions] = useFormState<CfpFormFields>(
    {
      title: {
        en: "",
        it: "",
      },
      abstract: {
        en: "",
        it: "",
      },
      elevatorPitch: {
        en: "",
        it: "",
      },
      languages: [],
      speakerAvailabilities: {},
    },
    {
      withIds: true,
    },
  );

  const { checkbox } = formOptions;

  const { data: conferenceData } = useCfpFormQuery({
    variables: {
      conference: conferenceCode,
    },
  });

  const { data: participantData } = useParticipantDataQuery({
    variables: {
      conference: conferenceCode,
    },
  });

  const validAvailabilityKeys = conferenceData?.conference
    ? getAvailabilitySlotKeys(
        conferenceData.conference.start,
        conferenceData.conference.end,
      )
    : undefined;

  const submitSubmission = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();

    onSubmit({
      title: filterOutInactiveLanguages(
        formState.values.title,
        formState.values.languages,
      ),
      abstract: filterOutInactiveLanguages(
        formState.values.abstract,
        formState.values.languages,
      ),
      topic: formState.values.topic,
      languages: formState.values.languages,
      type: formState.values.type,
      length: formState.values.length,
      elevatorPitch: filterOutInactiveLanguages(
        formState.values.elevatorPitch,
        formState.values.languages,
      ),
      notes: formState.values.notes,
      audienceLevel: formState.values.audienceLevel,
      speakerLevel: formState.values.speakerLevel,
      previousTalkVideo: formState.values.previousTalkVideo,
      shortSocialSummary: formState.values.shortSocialSummary,
      participantWebsite: formState.values.participantWebsite,
      participantBio: formState.values.participantBio,
      participantTwitterHandle: formState.values.participantTwitterHandle,
      participantInstagramHandle: formState.values.participantInstagramHandle,
      participantLinkedinUrl: formState.values.participantLinkedinUrl,
      participantFacebookUrl: formState.values.participantFacebookUrl,
      participantMastodonHandle: formState.values.participantMastodonHandle,
      participantPhoto:
        formState.values.participantPhoto ??
        participantData.me.participant?.photoId,
      acceptedPrivacyPolicy: formState.values.acceptedPrivacyPolicy,
      speakerAvailabilities: normalizeSpeakerAvailabilities(
        formState.values.speakerAvailabilities,
        validAvailabilityKeys,
      ),
      materials: formState.values.materials,
      doNotRecord: formState.values.doNotRecord,
    });
  };

  const allowedDurations = conferenceData?.conference.durations.filter(
    (d) =>
      d.allowedSubmissionTypes.findIndex(
        (i) => i.id === formState.values.type,
      ) !== -1,
  );

  useEffect(() => {
    if (!allowedDurations?.length) {
      return;
    }

    // When changing format we need to reset to the first
    // available duration of the new format, but only if the
    // duration is not allowed

    if (
      !allowedDurations.find(
        (duration) => duration.id === formState.values.length,
      )
    ) {
      formState.setField("length", allowedDurations[0].id);
    }
  }, [formState.values.type]);

  useEffect(() => {
    if (submission) {
      formState.setField("type", submission!.type.id);
      formState.setField("title", submission!.multilingualTitle);
      formState.setField(
        "elevatorPitch",
        submission!.multilingualElevatorPitch,
      );
      formState.setField("topic", submission!.topic?.id);
      formState.setField("length", submission!.duration.id);
      formState.setField("audienceLevel", submission!.audienceLevel.id);
      formState.setField(
        "languages",
        submission!.languages.map((l) => l.code),
      );
      formState.setField("abstract", submission!.multilingualAbstract);
      formState.setField("notes", submission!.notes);
      formState.setField("shortSocialSummary", submission!.shortSocialSummary);
      formState.setField("acceptedPrivacyPolicy", true);
      formState.setField(
        "materials",
        submission!.materials.map((material) => ({
          type: material.fileId ? "file" : "link",
          id: material.id,
          fileId: material.fileId,
          url: material.url,
          name: material.name,
        })),
      );
      formState.setField("doNotRecord", submission!.doNotRecord);
    }

    if (participantData.me.participant) {
      formState.setField("participantBio", participantData.me.participant.bio);
      formState.setField(
        "participantPhoto",
        participantData.me.participant.photoId,
      );
      formState.setField(
        "speakerLevel",
        participantData.me.participant.speakerLevel,
      );
      formState.setField(
        "previousTalkVideo",
        participantData.me.participant.previousTalkVideo,
      );
      formState.setField(
        "participantWebsite",
        participantData.me.participant.website,
      );
      formState.setField(
        "participantMastodonHandle",
        participantData.me.participant.mastodonHandle,
      );
      formState.setField(
        "participantInstagramHandle",
        participantData.me.participant.instagramHandle,
      );
      formState.setField(
        "participantLinkedinUrl",
        participantData.me.participant.linkedinUrl,
      );
      formState.setField(
        "participantFacebookUrl",
        participantData.me.participant.facebookUrl,
      );
      formState.setField(
        "participantTwitterHandle",
        participantData.me.participant.twitterHandle,
      );
      formState.setField(
        "speakerAvailabilities",
        normalizeSpeakerAvailabilities(
          participantData.me.participant.speakerAvailabilities,
          validAvailabilityKeys,
        ),
      );
    }
  }, []);

  const hasValidationErrors =
    submissionData?.mutationOp.__typename === "SendSubmissionErrors";

  const getErrors = (key: GetErrorsKey): any =>
    (submissionData?.mutationOp.__typename === "SendSubmissionErrors" &&
      submissionData!.mutationOp.errors[key]) ||
    [];

  const onChangeAvailability = (date: string, choice: AvailabilityChoice) => {
    formState.setField(
      "speakerAvailabilities",
      updateSpeakerAvailability(
        formState.values.speakerAvailabilities,
        date,
        choice,
      ),
    );
  };

  return (
    <form onSubmit={submitSubmission} autoComplete="off">
      <ProposalSection
        allowedDurations={allowedDurations}
        formState={formState}
        getErrors={getErrors}
        conferenceData={conferenceData}
        formOptions={formOptions}
      />

      <Spacer size="medium" />

      <AboutYouSection getErrors={getErrors} formOptions={formOptions} />

      <Spacer size="medium" />

      <AvailabilitySection
        onChangeAvailability={onChangeAvailability}
        speakerAvailabilities={formState.values.speakerAvailabilities}
        conferenceData={conferenceData}
      />

      {submission?.status === "accepted" && (
        <>
          <Spacer size="medium" />

          <MaterialsSection
            formState={formState}
            getErrors={getErrors}
            formOptions={formOptions}
            conferenceData={conferenceData}
            submission={submission}
          />
        </>
      )}

      <Spacer size="medium" />

      <PublicProfileCard
        me={participantData.me}
        formOptions={formOptions}
        photoRequired={true}
        getParticipantValidationError={(field) =>
          getErrors(
            `validationSpeaker${field[0].toUpperCase()}${field.substring(1)}` as any,
          )
        }
      />

      <Spacer size="medium" />

      {!submission && (
        <>
          <label>
            <HorizontalStack gap="small" alignItems="center">
              <Checkbox
                {...checkbox("acceptedPrivacyPolicy")}
                checked={formState.values.acceptedPrivacyPolicy}
              />
              <Text size={2} weight="strong">
                <FormattedMessage
                  id="global.acceptPrivacyPolicy"
                  values={{
                    link: (
                      <Link
                        className="underline"
                        target="_blank"
                        href={createHref({
                          path: "/privacy-policy",
                          locale: language,
                        })}
                      >
                        Privacy Policy
                      </Link>
                    ),
                  }}
                />
              </Text>
            </HorizontalStack>
          </label>
          <Spacer size="medium" />
        </>
      )}

      <Grid cols={2}>
        <div>
          <Text weight="strong" uppercase color="grey-900" size="label3">
            <FormattedMessage id="cfp.grantsLabel" />
          </Text>
          <Spacer size="thin" />
          <Text color="grey-700" size="label3">
            <FormattedMessage
              id="cfp.grantsCheckbox"
              values={{
                grantsCta: (
                  <Link
                    href={createHref({
                      path: "/grants-info",
                      locale: language,
                    })}
                    target="_blank"
                  >
                    <Text
                      decoration="underline"
                      color="grey-700"
                      hoverColor="green"
                      size="label3"
                    >
                      <FormattedMessage id="cfp.grantsCta" />
                    </Text>
                  </Link>
                ),
              }}
            />
          </Text>
        </div>
        <div className="flex justify-center items-end flex-col">
          {(hasValidationErrors || submissionError?.message) && (
            <Text size="label3" color="red">
              <FormattedMessage id="cfp.validationErrors" />
            </Text>
          )}
          <Spacer size="small" />
          <Button
            fullWidth="mobile"
            variant="secondary"
            disabled={
              submissionLoading ||
              submissionData?.mutationOp?.__typename === "Submission" ||
              !formState.values.acceptedPrivacyPolicy
            }
          >
            {submissionLoading && <FormattedMessage id="cfp.loading" />}
            {!submissionLoading && <FormattedMessage id="cfp.submit" />}
          </Button>
        </div>
      </Grid>
    </form>
  );
};
