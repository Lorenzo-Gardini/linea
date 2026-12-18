import { ApiError } from '../api/client';

type T = (key: string, params?: Record<string, string | number>) => string;

/** The translated text for an API error code, else the server's message. */
export function errorText(t: T, error: unknown): string {
  if (!(error instanceof ApiError)) return t('error.unexpected');
  const key = `error.${error.code}`;
  const text = t(key, { message: error.message });
  return text === key ? error.message : text;
}
