import { describe, expect, it } from 'vitest';
import en from './en.json';
import it_ from './it.json';
import { pickLanguage, translate } from './i18n';

describe('i18n', () => {
  it('has the same keys in every language', () => {
    expect(Object.keys(it_).sort()).toEqual(Object.keys(en).sort());
  });

  it('falls back to English, then to the key', () => {
    expect(translate('it', '__test.only_en')).toBe('only in English');
    expect(translate('it', 'missing.key')).toBe('missing.key');
  });

  it('interpolates parameters', () => {
    expect(translate('en', 'progress.fraction', { done: 2, total: 12 })).toBe('2/12');
  });

  it('picks the language from settings, then the browser, then English', () => {
    expect(pickLanguage(null, ['it-IT', 'en'])).toBe('it');
    expect(pickLanguage(null, ['de-DE'])).toBe('en');
    expect(pickLanguage('en', ['it-IT'])).toBe('en');
  });
});
