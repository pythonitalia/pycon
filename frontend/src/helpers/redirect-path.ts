const PLACEHOLDER_ORIGIN = "https://redirect.invalid";

export const getRedirectPath = (
  next: string | string[] | undefined,
  fallback = "/profile",
) => {
  const path = Array.isArray(next) ? next[0] : next;

  if (!path?.startsWith("/")) {
    return fallback;
  }

  try {
    // Browsers drop tabs and newlines and read "\" as "/", so a path that looks
    // local can still resolve to another host.
    const url = new URL(path, PLACEHOLDER_ORIGIN);

    if (url.origin !== PLACEHOLDER_ORIGIN) {
      return fallback;
    }

    return `${url.pathname}${url.search}${url.hash}`;
  } catch {
    return fallback;
  }
};

export const getRedirectParams = (next: string | string[] | undefined) =>
  next ? { next: encodeURIComponent(getRedirectPath(next)) } : undefined;
