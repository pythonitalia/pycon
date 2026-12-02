import type { NextApiRequest, NextApiResponse } from "next";

import { createClient } from "~/apollo/create-client";
import { TitleSubtitleCard } from "~/components/social-card-images/title-subtitle-card";
import { sendSocialCard } from "~/helpers/social-card";
import { queryTalk } from "~/types";

export const handler = async (req: NextApiRequest, res: NextApiResponse) => {
  const client = createClient();

  const language = req.query.lang as string;
  const slug = req.query.slug as string;

  const {
    data: { conference },
  } = await queryTalk(client, {
    slug,
    language,
    code: process.env.conferenceCode,
  });

  const talk = conference?.talk;

  const title = talk.title;
  const speakers = talk.speakers.map((speaker) => speaker.fullName).join(", ");

  await sendSocialCard(
    res,
    <TitleSubtitleCard title={title} subtitle={speakers} tag={talk.type} />,
  );
};

export default handler;
