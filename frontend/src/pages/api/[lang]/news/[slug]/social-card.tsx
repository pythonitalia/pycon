import type { NextApiRequest, NextApiResponse } from "next";

import { createClient } from "~/apollo/create-client";
import { TitleSubtitleCard } from "~/components/social-card-images/title-subtitle-card";
import { sendSocialCard } from "~/helpers/social-card";
import { queryNewsArticle } from "~/types";

const handler = async (req: NextApiRequest, res: NextApiResponse) => {
  const client = createClient();

  const language = req.query.lang as string;
  const slug = req.query.slug as string;

  const {
    data: { newsArticle },
  } = await queryNewsArticle(client, {
    slug,
    language,
    hostname: process.env.cmsHostname,
  });

  const title = newsArticle?.title;
  const excerpt = newsArticle?.excerpt;

  await sendSocialCard(
    res,
    <TitleSubtitleCard title={title} subtitle={excerpt} />,
  );
};

export default handler;
