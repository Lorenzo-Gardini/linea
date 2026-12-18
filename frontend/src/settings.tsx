// Settings loaded once and shared: they decide the language and the onboarding redirect.
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { api } from './api/client';
import type { SettingsPatch, SettingsView } from './api/types';
import { pickLanguage, translate } from './i18n/i18n';

interface SettingsContextValue {
  settings: SettingsView;
  update: (patch: SettingsPatch) => Promise<SettingsView>;
}

const SettingsContext = createContext<SettingsContextValue | null>(null);

export function SettingsProvider({ children, fallback }: { children: ReactNode; fallback: ReactNode }) {
  const [settings, setSettings] = useState<SettingsView | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    api.get<SettingsView>('/settings').then(setSettings, (e: unknown) =>
      setFailure(e instanceof Error ? e.message : String(e)),
    );
  }, [attempt]);
  const update = useCallback(async (patch: SettingsPatch) => {
    const next = await api.put<SettingsView>('/settings', patch);
    setSettings(next);
    return next;
  }, []);
  if (failure !== null) {
    // before settings load there is no language setting: use the browser's
    const language = pickLanguage(null, navigator.languages);
    return (
      <main className="screen narrow onboarding">
        <p role="alert">{translate(language, 'app.start_failed', { error: failure })}</p>
        <button
          type="button"
          className="primary"
          onClick={() => {
            setFailure(null);
            setAttempt((n) => n + 1);
          }}
        >
          {translate(language, 'app.retry')}
        </button>
      </main>
    );
  }
  if (!settings) return fallback;
  return <SettingsContext value={{ settings, update }}>{children}</SettingsContext>;
}

export function useSettings(): SettingsContextValue {
  const value = useContext(SettingsContext);
  if (!value) throw new Error('useSettings outside SettingsProvider');
  return value;
}
