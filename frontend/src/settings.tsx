// Settings loaded once and shared: they decide the language and the onboarding redirect.
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { api } from './api/client';
import type { SettingsPatch, SettingsView } from './api/types';

interface SettingsContextValue {
  settings: SettingsView;
  update: (patch: SettingsPatch) => Promise<SettingsView>;
}

const SettingsContext = createContext<SettingsContextValue | null>(null);

export function SettingsProvider({ children, fallback }: { children: ReactNode; fallback: ReactNode }) {
  const [settings, setSettings] = useState<SettingsView | null>(null);
  useEffect(() => {
    void api.get<SettingsView>('/settings').then(setSettings);
  }, []);
  const update = useCallback(async (patch: SettingsPatch) => {
    const next = await api.put<SettingsView>('/settings', patch);
    setSettings(next);
    return next;
  }, []);
  if (!settings) return fallback;
  return <SettingsContext value={{ settings, update }}>{children}</SettingsContext>;
}

export function useSettings(): SettingsContextValue {
  const value = useContext(SettingsContext);
  if (!value) throw new Error('useSettings outside SettingsProvider');
  return value;
}
