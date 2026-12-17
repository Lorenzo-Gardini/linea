// fetch wrapper for /api: JSON, the X-Planner header (ADR-0010) and the error envelope.

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly opIndex: number | null;
  readonly extra: Record<string, unknown>;

  constructor(status: number, body: Record<string, unknown>) {
    const { code, message, op_index, ...extra } = body;
    super(typeof message === 'string' ? message : `HTTP ${status}`);
    this.status = status;
    this.code = typeof code === 'string' ? code : `http_${status}`;
    this.opIndex = typeof op_index === 'number' ? op_index : null;
    this.extra = extra;
  }
}

async function request<T>(method: string, path: string, body?: unknown, signal?: AbortSignal) {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (method !== 'GET') headers['X-Planner'] = '1';
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });
  if (response.status === 204) return undefined as T;
  const data: unknown = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = (data as { error?: Record<string, unknown> }).error ?? {};
    throw new ApiError(response.status, error);
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>('GET', path),
  post: <T>(path: string, body?: unknown, signal?: AbortSignal) =>
    request<T>('POST', path, body, signal),
  put: <T>(path: string, body: unknown) => request<T>('PUT', path, body),
  del: (path: string) => request<undefined>('DELETE', path),
};
