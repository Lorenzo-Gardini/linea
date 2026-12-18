import { describe, expect, it } from 'vitest';
import { relativeTime } from './relativeTime';

const now = new Date('2026-12-18T12:00:00Z');
const ago = (seconds: number) => new Date(now.getTime() - seconds * 1000);

describe('relativeTime', () => {
  it('uses the largest whole unit', () => {
    expect(relativeTime(ago(2 * 86400), now, 'en')).toBe('2 days ago');
    expect(relativeTime(ago(3 * 3600), now, 'en')).toBe('3 hours ago');
    expect(relativeTime(ago(14 * 86400), now, 'en')).toBe('2 weeks ago');
  });

  it('is localized and natural', () => {
    expect(relativeTime(ago(3 * 86400), now, 'it')).toBe('3 giorni fa');
    expect(relativeTime(ago(86400), now, 'en')).toBe('yesterday');
    expect(relativeTime(ago(5), now, 'en')).toBe('now');
  });
});
