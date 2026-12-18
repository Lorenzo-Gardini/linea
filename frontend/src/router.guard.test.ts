import { afterEach, describe, expect, it, vi } from 'vitest';

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

describe('navigate with a leave guard', () => {
  it('ignores a second navigation while the guard is asking', async () => {
    const pushed: string[] = [];
    vi.stubGlobal('window', {
      location: { pathname: '/projects/p1' },
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => true,
    });
    vi.stubGlobal('history', { pushState: (_: unknown, __: string, path: string) => pushed.push(path) });
    const { navigate, setLeaveGuard } = await import('./router');
    let answer: (leave: boolean) => void = () => {};
    const guard = vi.fn(() => new Promise<boolean>((resolve) => (answer = resolve)));
    setLeaveGuard(guard);
    const first = navigate('/');
    const second = navigate('/settings');
    answer(true);
    await Promise.all([first, second]);
    expect(guard).toHaveBeenCalledTimes(1);
    expect(pushed).toEqual(['/']);
  });
});
