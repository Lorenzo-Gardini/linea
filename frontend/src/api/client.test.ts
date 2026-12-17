import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api } from './client';

function respond(status: number, body: unknown) {
  return vi.fn(async () => new Response(JSON.stringify(body), { status }));
}

afterEach(() => vi.unstubAllGlobals());

describe('api client', () => {
  it('sends JSON and the X-Planner header on POST', async () => {
    const fetch = respond(200, { ok: true });
    vi.stubGlobal('fetch', fetch);
    await api.post('/projects', { title: 'A' });
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('/api/projects');
    expect(init.method).toBe('POST');
    expect(new Headers(init.headers).get('X-Planner')).toBe('1');
    expect(init.body).toBe('{"title":"A"}');
  });

  it('throws ApiError with code and op index', async () => {
    vi.stubGlobal(
      'fetch',
      respond(422, { error: { code: 'cycle', message: 'loop', op_index: 0 } }),
    );
    const error = await api.post('/projects/x/changes', {}).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 422, code: 'cycle', opIndex: 0, message: 'loop' });
  });

  it('returns undefined for 204', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(null, { status: 204 })));
    await expect(api.del('/projects/x')).resolves.toBeUndefined();
  });
});
