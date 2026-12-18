import { useT } from '../../i18n/i18n';
import { Link } from '../../ui/Link';

export function Home() {
  const t = useT();
  return (
    <main className="page">
      <header className="app-header">
        <h1>{t('home.title')}</h1>
        <Link to="/settings">{t('settings.title')}</Link>
      </header>
    </main>
  );
}
