import { Link } from "@python-italia/pycon-styleguide";
import type { JSX } from "react";

import {
  type DeadlineEnd as DeadlineEndData,
  formatAnywhereOnEarthDate,
  formatDeadlineDate,
  formatDeadlineDateTime,
} from "~/helpers/deadlines";
import { useCurrentLanguage } from "~/locale/context";

const ANYWHERE_ON_EARTH_URL = "https://www.timeanddate.com/time/zones/aoe";

type Props = {
  deadline: DeadlineEndData;
  withTime: boolean;
};

export const DeadlineEnd = ({ deadline, withTime }: Props): JSX.Element => {
  const language = useCurrentLanguage();

  if (!deadline.endsAnywhereOnEarth) {
    return (
      <>
        {withTime
          ? formatDeadlineDateTime(deadline.end, language)
          : formatDeadlineDate(deadline.end, language)}
      </>
    );
  }

  return (
    <>
      {formatAnywhereOnEarthDate(deadline.end, language)}{" "}
      <Link
        href={ANYWHERE_ON_EARTH_URL}
        target="_blank"
        rel="noopener noreferrer"
        className="underline"
      >
        AoE
      </Link>
    </>
  );
};
