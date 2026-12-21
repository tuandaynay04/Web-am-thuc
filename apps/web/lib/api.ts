import { getAccessToken, getBearerToken } from '@/lib/auth/token';

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  'http://localhost:3001/api/v1';

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(
    `${API_URL}${path}`,
    {
      ...options,
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    },
  );

  const body = await response
    .json()
    .catch(() => null);

  if (!response.ok) {
    throw new Error(
      body?.message ??
        `API error ${response.status}`,
    );
  }

  return body as T;
}

export async function authApiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const session = getAccessToken();

  if (!session) {
    throw new Error(
      'Bạn chưa đăng nhập',
    );
  }

  const bearer = getBearerToken();

  return apiFetch<T>(
    path,
    {
      ...options,
      headers: {
        ...(bearer
          ? { Authorization: `Bearer ${bearer}` }
          : {}),
        ...options.headers,
      },
    },
  );
}