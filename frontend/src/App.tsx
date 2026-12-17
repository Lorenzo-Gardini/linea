import { useEffect } from 'react';
import { I18nProvider, pickLanguage, useT } from './i18n/i18n';
import { useRoute } from './router';
import { SettingsProvider, useSettings } from './settings';

function Screens() {
  const t = useT();
  const route = useRoute();
  const { settings } = useSettings();
  if (settings.needs_onboarding) return <main><h1>{t('app.name')}</h1></main>;
  switch (route.name) {
    case 'home':
    case 'project':
    case 'settings':
    case 'onboarding':
      return <main><h1>{t('app.name')}</h1></main>;
    case 'not_found':
      return <main><p>{t('app.not_found')}</p></main>;
  }
}

function Localized() {
  const { settings } = useSettings();
  const language = pickLanguage(settings.language.value, navigator.languages);
  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);
  return (
    <I18nProvider language={language}>
      <Screens />
    </I18nProvider>
  );
}

export function App() {
  return (
    <SettingsProvider fallback={<p className="loading">Planner…</p>}>
      <Localized />
    </SettingsProvider>
  );
}
