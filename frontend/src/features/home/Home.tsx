import { Ellipsis, MapPin, Plus } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../../api/client';
import type { ProjectSummary, ProjectView } from '../../api/types';
import { useLanguage, useT } from '../../i18n/i18n';
import { navigate } from '../../router';
import { ChoiceDialog } from '../../ui/ChoiceDialog';
import { errorText } from '../../ui/errors';
import { AppHeader } from '../../ui/AppHeader';
import { Link } from '../../ui/Link';
import { ProgressBar, Sep } from '../../ui/ProgressBar';
import { relativeTime } from '../../ui/relativeTime';

export function Home() {
  const t = useT();
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [error, setError] = useState('');
  const [toDelete, setToDelete] = useState<ProjectSummary | null>(null);

  useEffect(() => {
    api.get<ProjectSummary[]>('/projects').then(setProjects, (e: unknown) => setError(errorText(t, e)));
  }, [t]);

  async function create() {
    try {
      const view = await api.post<ProjectView>('/projects', { title: t('project.default_title') });
      void navigate(`/projects/${view.project.id}`);
    } catch (e) {
      setError(errorText(t, e));
    }
  }

  async function remove(project: ProjectSummary) {
    try {
      await api.del(`/projects/${project.id}`);
      setProjects((list) => list?.filter((p) => p.id !== project.id) ?? null);
    } catch (e) {
      setError(errorText(t, e));
    }
  }

  return (
    <main className="screen">
      <AppHeader>
        <Link to="/settings" className="shell-link">
          {t('settings.title')}
        </Link>
      </AppHeader>
      <div className="page-head">
        <h1>{t('home.title')}</h1>
      </div>
      {error && <p className="danger" role="alert">{error}</p>}
      <ul className="card-grid">
        <li className="card new-card">
          <button type="button" onClick={() => void create()}>
            <Plus size={22} aria-hidden="true" />
            {t('home.new_project')}
          </button>
        </li>
        {projects?.map((p) => (
          <ProjectCard key={p.id} project={p} onDelete={() => setToDelete(p)} />
        ))}
      </ul>
      <ChoiceDialog
        open={toDelete !== null}
        title={t('home.delete_title')}
        choices={[
          { value: 'cancel', label: t('action.cancel') },
          { value: 'delete', label: t('action.delete'), danger: true },
        ]}
        onClose={(value) => {
          if (value === 'delete' && toDelete) void remove(toDelete);
          setToDelete(null);
        }}
      >
        <p>{t('home.delete_body', { title: toDelete?.title ?? '' })}</p>
      </ChoiceDialog>
    </main>
  );
}

function ProjectCard({ project, onDelete }: { project: ProjectSummary; onDelete: () => void }) {
  const t = useT();
  const language = useLanguage();
  const menuId = `menu-${project.id}`;
  return (
    <li className="card">
      {project.readable ? (
        <>
          <h2 className="card-title">
            <Link to={`/projects/${project.id}`}>{project.title}</Link>
          </h2>
          {project.goal_excerpt && <p className="card-goal">{project.goal_excerpt}</p>}
          <ProgressBar progress={project.progress} label={t('progress.label')} />
          <p className="card-meta">
            {project.next_ready_title && (
              <span className="status status-ready next-stop">
                <MapPin size={13} strokeWidth={2.5} aria-hidden="true" />
                <span>{t('home.next_stop', { title: project.next_ready_title })}</span>
              </span>
            )}
            {project.ready_count > 0 && (
              <>
                {project.next_ready_title && <> <Sep /> </>}
                {t('home.ready_count', { count: project.ready_count })}
              </>
            )}
            {project.ready_count > 0 && project.updated_at && <> <Sep /> </>}
            {project.updated_at && relativeTime(new Date(project.updated_at), new Date(), language)}
          </p>
        </>
      ) : (
        <>
          <h2 className="card-title">{project.title}</h2>
          <p className="danger">{t('home.unreadable', { error: project.error ?? '' })}</p>
        </>
      )}
      <button
        type="button"
        className="card-menu-button"
        popoverTarget={menuId}
        aria-label={t('home.actions_for', { title: project.title })}
        style={{ anchorName: `--${menuId}` } as React.CSSProperties}
      >
        <Ellipsis size={18} aria-hidden="true" />
      </button>
      <div
        id={menuId}
        popover="auto"
        className="menu"
        style={{ positionAnchor: `--${menuId}` } as React.CSSProperties}
      >
        <button
          type="button"
          onClick={(e) => {
            (e.currentTarget.parentElement as HTMLElement).hidePopover();
            onDelete();
          }}
        >
          {t('action.delete')}
        </button>
      </div>
    </li>
  );
}
