import type { Language } from "~/locale/languages";

export const formatDeadlineDate = (datetime: string, language: Language) => {
  const d = new Date(datetime);

  const formatter = new Intl.DateTimeFormat(language, {
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  return formatter.format(d);
};

export const formatDeadlineTime = (datetime: string, language: Language) => {
  const d = new Date(datetime);

  const formatter = new Intl.DateTimeFormat(language, {
    hour: "numeric",
    minute: "numeric",
    timeZoneName: "short",
  });

  return formatter.format(d);
};

export const formatDeadlineDateTime = (
  datetime: string,
  language: Language,
) => {
  const d = new Date(datetime);

  const formatter = new Intl.DateTimeFormat(language, {
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "numeric",
    minute: "numeric",
    timeZoneName: "short",
  });

  return formatter.format(d);
};

export type DeadlineEnd = {
  end: string;
  endsAnywhereOnEarth: boolean;
};

// IANA zone names invert the sign: Etc/GMT+12 is UTC-12.
const ANYWHERE_ON_EARTH = "Etc/GMT+12";

export const formatAnywhereOnEarthDate = (
  datetime: string,
  language: Language,
): string =>
  new Intl.DateTimeFormat(language, {
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: ANYWHERE_ON_EARTH,
  }).format(new Date(datetime));
