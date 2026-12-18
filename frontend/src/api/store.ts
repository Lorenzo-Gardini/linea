// Client state of one open project. The server is the source of truth: every response
// replaces the view. Mutations are chained so they reach the server in the order made.
import { useEffect, useState, useSyncExternalStore } from 'react';
import { ApiError, api } from './client';
import type { ChatResult, Operation, ProjectView } from './types';

export interface ProjectState {
  view: ProjectView | null;
  error: ApiError | null;
  busy: boolean;
}

export class ProjectStore {
  private state: ProjectState = { view: null, error: null, busy: false };
  private listeners = new Set<() => void>();
  private queue: Promise<unknown> = Promise.resolve();
  private pending = 0;
  readonly id: string;

  constructor(id: string) {
    this.id = id;
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  getSnapshot = () => this.state;

  private set(patch: Partial<ProjectState>) {
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((l) => l());
  }

  /** Run `call` after every earlier mutation; true when it succeeded. */
  private run<T>(call: () => Promise<T>, onOk: (result: T) => void): Promise<boolean> {
    this.pending += 1;
    this.set({ busy: true });
    const result = this.queue.then(async () => {
      try {
        onOk(await call());
        this.set({ error: null });
        return true;
      } catch (e) {
        if (e instanceof DOMException && e.name === 'AbortError') throw e; // the chat's Cancel
        // anything else (e.g. the server is not running) must be visible, never silent
        const error = e instanceof ApiError ? e : new ApiError(0, { code: 'network', message: String(e) });
        this.set({ error });
        return false;
      } finally {
        this.pending -= 1;
        this.set({ busy: this.pending > 0 });
      }
    });
    this.queue = result.catch(() => undefined);
    return result;
  }

  private path(suffix = '') {
    return `/projects/${this.id}${suffix}`;
  }

  load() {
    return this.run(() => api.get<ProjectView>(this.path()), (view) => this.set({ view }));
  }

  /**
   * `operations` may be a function of the view: it runs when the change set's turn comes, so a
   * change made right after another (double click, Space twice) builds on the newest view.
   */
  apply(operations: Operation[] | ((view: ProjectView | null) => Operation[])) {
    return this.run(
      () =>
        api.post<ProjectView>(this.path('/changes'), {
          operations: typeof operations === 'function' ? operations(this.state.view) : operations,
        }),
      (view) => this.set({ view }),
    );
  }

  save(force = false) {
    return this.run(
      () => api.post<ProjectView>(this.path('/save'), { force }),
      (view) => this.set({ view }),
    );
  }

  /** Resolves to 'abandoned' for a never-saved project. */
  async discard(): Promise<'ok' | 'abandoned' | 'error'> {
    let abandoned = false;
    const ok = await this.run(
      () => api.post<ProjectView | { abandoned: true }>(this.path('/discard')),
      (result) => {
        if ('abandoned' in result) abandoned = true;
        else this.set({ view: result });
      },
    );
    return !ok ? 'error' : abandoned ? 'abandoned' : 'ok';
  }

  async chat(message: string, signal?: AbortSignal): Promise<ChatResult | null> {
    let reply: ChatResult | null = null;
    await this.run(
      () => api.post<ChatResult>(this.path('/chat'), { message }, signal),
      (result) => {
        reply = result;
        this.set({ view: result.view });
      },
    );
    return reply;
  }

  clearError() {
    this.set({ error: null });
  }
}

export function useProject(id: string) {
  const [store] = useState(() => new ProjectStore(id));
  useEffect(() => {
    void store.load();
  }, [store]);
  const state = useSyncExternalStore(store.subscribe, store.getSnapshot);
  return { ...state, store };
}
