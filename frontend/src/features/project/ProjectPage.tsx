import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { useProject } from '../../api/store';
import { useT } from '../../i18n/i18n';
import { errorText } from '../../ui/errors';
import { Link } from '../../ui/Link';
import { ProgressBar } from '../../ui/ProgressBar';
import { Graph, type GraphActions } from './Graph';

/** Zoom with a view transition when available, instantly under reduced motion (N9). */
function withTransition(update: () => void, after: () => void) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!document.startViewTransition || reduced) {
    flushSync(update);
    after();
    return;
  }
  void document.startViewTransition(() => flushSync(update)).finished.then(after);
}

export function ProjectPage({ id }: { id: string }) {
  const t = useT();
  const { view, error } = useProject(id);
  const [zoom, setZoom] = useState<string | null>(null);
  const current = useRef<HTMLElement>(null);

  const zoomTo = useCallback((target: string | null) => {
    withTransition(
      () => setZoom(target),
      () => current.current?.focus(), // focus follows the level (MWG: route focus after the transition)
    );
  }, []);
  const actions: GraphActions = useMemo(() => ({ onZoom: zoomTo, onOpen: () => {} }), [zoomTo]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && zoom !== null) zoomTo(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [zoom, zoomTo]);

  if (!view) {
    return (
      <main className="page">
        {error ? <p className="danger" role="alert">{errorText(t, error)}</p> : <p>{t('app.loading')}</p>}
        <Link to="/">← {t('app.home')}</Link>
      </main>
    );
  }

  const project = view.project;
  const composite = zoom ? project.nodes.find((n) => n.id === zoom) : undefined;
  const levelEmpty = !project.nodes.some((n) => n.parent_id === zoom);

  return (
    <div className="project-layout">
      <header className="project-header">
        <Link to="/">← {t('app.home')}</Link>
        <h1>{project.title}</h1>
        <ProgressBar progress={view.progress} label={t('progress.label')} />
      </header>
      <nav aria-label={t('graph.breadcrumb')} className="breadcrumb">
        <ol>
          <li>
            {composite ? (
              <button type="button" className="link-button" onClick={() => zoomTo(null)}>
                {project.title}
              </button>
            ) : (
              <span aria-current="page" tabIndex={-1} ref={current}>
                {project.title}
              </span>
            )}
          </li>
          {composite && (
            <li>
              <span aria-current="page" tabIndex={-1} ref={current}>
                {composite.title}
              </span>
            </li>
          )}
        </ol>
      </nav>
      {error && <p className="danger" role="alert">{errorText(t, error)}</p>}
      <section className="canvas" aria-label={t('graph.canvas')}>
        {levelEmpty ? (
          <p className="empty-level">{t('graph.empty')}</p>
        ) : (
          <Graph key={zoom ?? 'root'} view={view} parent={zoom} actions={actions} />
        )}
      </section>
    </div>
  );
}
