const readList = (name: string) =>
  (new URLSearchParams(window.location.search).get(name) ?? "")
    .split(",")
    .filter(Boolean);

export const readUrlState = () => ({
  excludeTags: readList("exclude"),
  seen: readList("seen"),
});

const itemUrl = (startUrl: string, itemId: string) =>
  startUrl.replace(/start\/$/, `${itemId}/`);

export const itemUrlKeepingState = (startUrl: string, itemId: string) =>
  itemUrl(startUrl, itemId) + window.location.search;

export const writeUrlState = ({
  startUrl,
  itemId,
  excludeTags,
  seen,
}: {
  startUrl: string;
  itemId: string | null;
  excludeTags: string[];
  seen: string[];
}) => {
  const params = new URLSearchParams();
  if (excludeTags.length > 0) {
    params.set("exclude", excludeTags.join(","));
  }
  if (seen.length > 0) {
    params.set("seen", seen.join(","));
  }
  const query = params.toString();
  const path = itemId ? itemUrl(startUrl, itemId) : startUrl;
  window.history.replaceState(null, "", `${path}${query ? `?${query}` : ""}`);
};
