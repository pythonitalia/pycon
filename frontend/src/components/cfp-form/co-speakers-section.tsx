import {
  Button,
  CardPart,
  Grid,
  Heading,
  HorizontalStack,
  Input,
  MultiplePartsCard,
  Spacer,
  Text,
} from "@python-italia/pycon-styleguide";
import { FormattedMessage } from "react-intl";
import type { FormState, StateErrors } from "react-use-form-state";
import { useTranslatedMessage } from "~/helpers/use-translated-message";
import type { CfpFormFields, GetErrorsKey } from ".";

type Props = {
  formState: FormState<CfpFormFields, StateErrors<CfpFormFields>>;
  getErrors: (field: GetErrorsKey) => any;
};

const MAX_CO_SPEAKERS = 2;

export const CoSpeakersSection = ({ formState, getErrors }: Props) => {
  const coSpeakerEmails = formState.values.coSpeakerEmails ?? [];
  const errors: string[] = getErrors("validationCoSpeakerEmails");
  const emailPlaceholder = useTranslatedMessage(
    "cfp.coSpeakers.emailPlaceholder",
  );

  const setCoSpeakerEmails = (emails: string[]) =>
    formState.setField("coSpeakerEmails", emails);

  const updateEmail = (index: number, value: string) =>
    setCoSpeakerEmails(
      coSpeakerEmails.map((email, emailIndex) =>
        emailIndex === index ? value : email,
      ),
    );

  const removeEmail = (index: number) =>
    setCoSpeakerEmails(
      coSpeakerEmails.filter((_, emailIndex) => emailIndex !== index),
    );

  return (
    <MultiplePartsCard>
      <CardPart contentAlign="left">
        <Heading size={3}>
          <FormattedMessage id="cfp.coSpeakers.title" />
        </Heading>
      </CardPart>

      <CardPart background="milk" contentAlign="left">
        <Text size={2}>
          <FormattedMessage
            id="cfp.coSpeakers.description"
            values={{ max: MAX_CO_SPEAKERS }}
          />
        </Text>
        <Spacer size="medium" />
        <Grid cols={1} gap="medium">
          {coSpeakerEmails.map((email, index) => (
            <HorizontalStack gap="medium" alignItems="center" key={index}>
              <div className="w-full">
                <Input
                  name={`coSpeakerEmails.${index}`}
                  type="email"
                  placeholder={emailPlaceholder}
                  maxLength={254}
                  value={email}
                  onChange={(e) => updateEmail(index, e.target.value)}
                />
              </div>
              <div>
                <Button
                  size="small"
                  variant="secondary"
                  background="red"
                  type="button"
                  onClick={(e) => {
                    e.preventDefault();
                    removeEmail(index);
                  }}
                >
                  <FormattedMessage id="cfp.coSpeakers.remove" />
                </Button>
              </div>
            </HorizontalStack>
          ))}

          {errors.map((error, index) => (
            <Text key={index} size="label3" color="red">
              {error}
            </Text>
          ))}

          <div>
            <Button
              type="button"
              size="small"
              disabled={coSpeakerEmails.length >= MAX_CO_SPEAKERS}
              onClick={(e) => {
                e.preventDefault();
                setCoSpeakerEmails([...coSpeakerEmails, ""]);
              }}
            >
              <FormattedMessage id="cfp.coSpeakers.add" />
            </Button>
          </div>
        </Grid>
      </CardPart>
    </MultiplePartsCard>
  );
};
