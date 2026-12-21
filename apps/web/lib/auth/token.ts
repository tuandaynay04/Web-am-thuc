const AUTH_SESSION_FLAG_KEY =
  'web_am_thuc_authenticated';

export const AUTH_CHANGED_EVENT =
  'web-am-thuc-auth-changed';

let inMemoryAccessToken: string | null = null;

export function saveAccessToken(
  token: string,
) {
  inMemoryAccessToken = token;

  if (typeof window === 'undefined') {
    return;
  }

  // Keep only a non-secret session flag; the JWT itself lives in an httpOnly cookie.
  sessionStorage.setItem(
    AUTH_SESSION_FLAG_KEY,
    '1',
  );

  window.dispatchEvent(
    new Event(AUTH_CHANGED_EVENT),
  );
}

export function getAccessToken() {
  if (typeof window === 'undefined') {
    return null;
  }

  return (
    inMemoryAccessToken ??
    (sessionStorage.getItem(AUTH_SESSION_FLAG_KEY)
      ? 'cookie-session'
      : null)
  );
}

export function getBearerToken() {
  return inMemoryAccessToken;
}

export function removeAccessToken() {
  inMemoryAccessToken = null;

  if (typeof window === 'undefined') {
    return;
  }

  sessionStorage.removeItem(
    AUTH_SESSION_FLAG_KEY,
  );

  window.dispatchEvent(
    new Event(AUTH_CHANGED_EVENT),
  );
}