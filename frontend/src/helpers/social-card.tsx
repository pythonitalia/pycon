import { promises as fs } from "fs";
import path from "path";

import { ImageResponse } from "@vercel/og";
import type { NextApiResponse } from "next";
import type { ReactElement } from "react";

export type CardType = "social" | "social-square" | "social-twitter";

export const getSize = (cardType: CardType) => {
  switch (cardType) {
    case "social":
      return { width: 1200, height: 630 };
    case "social-twitter":
      return { width: 1200, height: 600 };
    case "social-square":
      return { width: 1200, height: 1200 };
  }
};

export const getTitleFontSize = (cardType: CardType) => {
  switch (cardType) {
    case "social":
    case "social-twitter":
      return 7;
    case "social-square":
      return 8;
  }
};

export const sendSocialCard = async (
  res: NextApiResponse,
  card: ReactElement,
) => {
  // Literal paths keep Next's file tracing to these assets instead of all of public/.
  const [regularFont, semiBoldFont] = await Promise.all([
    fs.readFile(
      path.join(
        process.cwd(),
        "public/social-card-font/GeneralSans-Regular.otf",
      ),
    ),
    fs.readFile(
      path.join(
        process.cwd(),
        "public/social-card-font/GeneralSans-Semibold.otf",
      ),
    ),
  ]);

  const image = new ImageResponse(card, {
    width: 1200,
    height: 630,
    fonts: [
      {
        name: "GeneralSans",
        data: regularFont,
        style: "normal",
        weight: 500,
      },
      {
        name: "GeneralSans",
        data: semiBoldFont,
        style: "normal",
        weight: 600,
      },
    ],
  });
  const body = Buffer.from(await image.arrayBuffer());

  image.headers.forEach((value, key) => res.setHeader(key, value));
  res.send(body);
};
