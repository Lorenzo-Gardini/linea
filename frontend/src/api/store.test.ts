import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProjectStore } from './store';
import type { ProjectView } from './types';

const view = (title: string) => ({ project: { title } }) as unknown as ProjectView;

afterEach(() => vi.unstubAllGlobals());

describe('ProjectStore', () => {
  it('sends mutations in order and keeps the last response', async () => {
    const sent: string[] = [];
    let releaseFirst: () => void = () => {};
    vi.stubGlobal(
      'fetch',
      vi.fn(async (_url: string, init: RequestInit) => {
        const title = JSON.parse(String(init.body)).operations[0].changes.title as string;
        sent.push(title);
        if (title === 'first') await new Promise<void>((r) => (releaseFirst = r));
        return new Response(JSON.stringify(view(title)), { status: 200 });
      }),
    );
    const store = new ProjectStore('p1');
    const rename = (title: string) => [{ op: 'update_project' as const, changes: { title } }];
    const a = store.apply(rename('first'));
    const b = store.apply(rename('second'));
    await vi.waitFor(() => expect(sent).toEqual(['first']));
    releaseFirst();
    await Promise.all([a, b]);
    expect(sent).toEqual(['first', 'second']);
    expect(store.getSnapshot().view?.project.title).toBe('second');
  });

  it('keeps the view and records the error on failure', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        new Response(JSON.stringify({ error: { code: 'cycle', message: 'm', op_index: 0 } }), {
          status: 422,
        }),
      ),
    );
    const store = new ProjectStore('p1');
    const ok = await store.apply([{ op: 'delete_node', id: 'n1' }]);
    expect(ok).toBe(false);
    expect(store.getSnapshot().error?.code).toBe('cycle');
  });
});

describe('ProjectStore with computed operations', () => {
  it('builds each change set from the view left by the previous one', async () => {
    let seq = 1;
    const seen: number[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.endsWith('/changes')) seq += 1;
        return new Response(JSON.stringify({ project: { next_node_seq: seq } }), { status: 200 });
      }),
    );
    const store = new ProjectStore('p1');
    await store.load();
    const add = (v: ProjectView | null) => {
      const next = v?.project.next_node_seq ?? 0;
      seen.push(next);
      return [{ op: 'add_node' as const, node: { id: `n${next}`, parent_id: null, title: 'x' } }];
    };
    await Promise.all([store.apply(add), store.apply(add)]);
    expect(seen).toEqual([1, 2]);
  });

  it('reports an unreachable server as an error instead of failing silently', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))));
    const store = new ProjectStore('p1');
    expect(await store.apply([{ op: 'delete_node', id: 'n1' }])).toBe(false);
    expect(store.getSnapshot().error?.code).toBe('network');
  });
});
