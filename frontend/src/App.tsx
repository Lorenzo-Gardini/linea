import { Suspense, lazy, useEffect } from 'react';
import { Home } from './features/home/Home';
import { Onboarding } from './features/onboarding/Onboarding';
import { SettingsPage } from './features/settings/SettingsPage';
import { I18nProvider, pickLanguage, useT } from './i18n/i18n';
import { navigate, useRoute } from './router';
import { SettingsProvider, useSettings } from './settings';
import { ErrorBoundary } from './ui/ErrorBoundary';

// the graph library loads only when a project opens
const ProjectPage = lazy(() =>
  import('./features/project/ProjectPage').then((m) => ({ default: m.ProjectPage })),
);

function Screens() {
  const t = useT();
  const route = useRoute();
  const { settings } = useSettings();
  const onboarding = settings.needs_onboarding && route.name !== 'onboarding';
  useEffect(() => {
    if (onboarding) void navigate('/onboarding', { replace: true, force: true });
  }, [onboarding]);
  if (onboarding) return null;
  switch (route.name) {
    case 'home':
      return <Home />;
    case 'onboarding':
      return <Onboarding />;
    case 'settings':
      return <SettingsPage />;
    case 'project':
      return (
        <Suspense fallback={<p className="loading">{t('app.loading')}</p>}>
          <ProjectPage key={route.id} id={route.id} />
        </Suspense>
      );
    case 'not_found':
      return <main className="page"><p>{t('app.not_found')}</p></main>;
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
      <ErrorBoundary>
        <Screens />
      </ErrorBoundary>
    </I18nProvider>
  );
}

export function App() {
  return (
    <SettingsProvider fallback={<p className="loading">Linea…</p>}>
      <Localized />
    </SettingsProvider>
  );
}
