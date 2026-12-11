import { createHash, timingSafeEqual } from "node:crypto";

// Compare secrets in constant time. Both sides are hashed so the buffers are
// always the same length; a missing value never matches.
const isValidSecret = (received, expected) => {
  if (typeof received !== "string" || !expected) return false;
  const hash = (value) => createHash("sha256").update(value).digest();
  return timingSafeEqual(hash(received), hash(expected));
};

export default async function handler(req, res) {
  const { secret, path } = req.body;

  if (!isValidSecret(secret, process.env.REVALIDATE_SECRET)) {
    return res.status(401).json({ message: "Invalid secret" });
  }

  if (!path) {
    return res.status(400).json({ message: "Invalid path" });
  }

  try {
    await res.revalidate(path);
    return res.json({ revalidated: true });
  } catch (err) {
    console.error(err);
    return res.status(500).send("Error revalidating");
  }
}
