// Minimal in-house i18n (ADR-0002, N10): JSON dictionaries, English fallback.
import { createContext, useCallback, useContext, type ReactNode } from 'react';
import en from './en.json';
import it from './it.json';

export type Language = 'en' | 'it';
type Params = Record<string, string | number>;

const DICTIONARIES: Record<Language, Record<string, string>> = { en, it };

export function pickLanguage(setting: string | null, browser: readonly string[]): Language {
  for (const candidate of [setting, ...browser]) {
    const base = candidate?.toLowerCase().split('-')[0];
    if (base === 'en' || base === 'it') return base;
  }
  return 'en';
}

export function translate(language: Language, key: string, params?: Params): string {
  const text = DICTIONARIES[language][key] || DICTIONARIES.en[key] || key; // "" = untranslated
  return params ? text.replace(/\{(\w+)\}/g, (all, name: string) => String(params[name] ?? all)) : text;
}

const LanguageContext = createContext<Language>('en');

export function I18nProvider({ language, children }: { language: Language; children: ReactNode }) {
  return <LanguageContext value={language}>{children}</LanguageContext>;
}

export function useLanguage(): Language {
  return useContext(LanguageContext);
}

export function useT() {
  const language = useLanguage();
  // stable per language: components use it in effect dependencies
  return useCallback((key: string, params?: Params) => translate(language, key, params), [language]);
}
