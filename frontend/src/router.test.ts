import { describe, expect, it } from 'vitest';
import { parseRoute } from './router';

describe('parseRoute', () => {
  it.each([
    ['/', { name: 'home' }],
    ['/settings', { name: 'settings' }],
    ['/onboarding', { name: 'onboarding' }],
    ['/projects/abc-1', { name: 'project', id: 'abc-1' }],
    ['/nope', { name: 'not_found' }],
  ])('%s', (path, route) => {
    expect(parseRoute(path)).toEqual(route);
  });
});

describe('parseRoute with a malformed address', () => {
  it('never throws', () => {
    expect(parseRoute('/projects/%E0')).toEqual({ name: 'not_found' });
  });
});
