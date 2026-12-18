import { Component, type ReactNode } from 'react';
import { useT } from '../i18n/i18n';

function Crashed() {
  const t = useT();
  return (
    <main className="screen narrow onboarding">
      <p role="alert">{t('app.crashed')}</p>
      <button type="button" className="primary" onClick={() => location.reload()}>
        {t('app.reload')}
      </button>
    </main>
  );
}

/** Last line of defence: a rendering error shows a way out instead of a blank page. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    return this.state.failed ? <Crashed /> : this.props.children;
  }
}
