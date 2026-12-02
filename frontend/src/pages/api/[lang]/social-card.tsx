import { promises as fs } from "fs";
import path from "path";

import type { NextApiRequest, NextApiResponse } from "next";

import { createClient } from "~/apollo/create-client";
import { Logo } from "~/components/logo";
import { sendSocialCard } from "~/helpers/social-card";
import type { Language } from "~/locale/languages";
import { querySocialCard } from "~/types";

const getDays = ({ start, end }: { start: string; end: string }) => {
  // assuming the same month
  const startDate = new Date(start);
  const endDate = new Date(end);

  return `${startDate.getUTCDate()} - ${endDate.getUTCDate()}`;
};

const getMonth = ({ end }: { end: string }, language: Language) => {
  const endDate = new Date(end);

  const formatter = new Intl.DateTimeFormat(language, {
    month: "long",
  });

  return formatter.format(endDate);
};

const getYear = ({ end }: { end: string }) => {
  const endDate = new Date(end);

  return endDate.getFullYear();
};

const handler = async (req: NextApiRequest, res: NextApiResponse) => {
  const client = createClient();
  const [mainIllustration, { data }] = await Promise.all([
    fs.readFile(
      path.join(process.cwd(), "public/images/main-illustration.png"),
    ),
    querySocialCard(client, {
      code: process.env.conferenceCode,
    }),
  ]);

  const language = req.query.lang as Language;

  await sendSocialCard(
    res,
    <div
      style={{
        background: "#000000",
        width: "100%",
        height: "100%",
        display: "flex",
        fontFamily: '"GeneralSans"',
      }}
    >
      <img
        width={600}
        height={"100%"}
        src={`data:image/png;base64,${mainIllustration.toString("base64")}`}
        alt=""
      />
      <div
        style={{
          display: "flex",
          flexDirection: "column",
        }}
      >
        <Logo
          style={{
            width: 1200 - 600 - 8,
            marginTop: "7px",
            marginBottom: "7px",
          }}
        />
        <div
          style={{
            background: "#34B4A1",
            display: "flex",
            width: 1200 - 600 - 14 - 6,
            height: 630 - 180 - 14 * 2,
            marginLeft: "7px",
            flexDirection: "column",
            justifyContent: "center",
            padding: "50px",
          }}
        >
          <div
            style={{
              fontSize: "48px",
              fontWeight: "semibold",
              marginBottom: "10px",
              display: "flex",
              textTransform: "uppercase",
            }}
          >
            Bologna
          </div>
          <div
            style={{
              fontSize: "48px",
              fontWeight: "semibold",
              marginBottom: "10px",
              display: "flex",
              textTransform: "uppercase",
            }}
          >
            {getDays(data.conference)}
          </div>
          <div
            style={{
              fontSize: "48px",
              fontWeight: "semibold",
              display: "flex",
              marginBottom: "10px",
              textTransform: "uppercase",
            }}
          >
            {getMonth(data.conference, language)} {getYear(data.conference)}
          </div>
          <div
            style={{
              fontSize: "32px",
              fontWeight: "semibold",
              display: "flex",
              color: "#ffffff",
              textTransform: "uppercase",
              marginTop: "auto",
            }}
          >
            {data.conference.name}
          </div>
        </div>
      </div>
    </div>,
  );
};

export default handler;
