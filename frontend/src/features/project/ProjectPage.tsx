import { ArrowLeft, Plus } from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { useProject } from '../../api/store';
import type { Operation, ProjectView } from '../../api/types';
import { useT } from '../../i18n/i18n';
import { ChoiceDialog } from '../../ui/ChoiceDialog';
import { errorText } from '../../ui/errors';
import { Link } from '../../ui/Link';
import { navigate, setLeaveGuard } from '../../router';
import { useSynced } from '../../ui/useSynced';
import { ProjectDetails } from './ProjectDetails';
import { BrandMark } from '../../ui/Brand';
import { ProgressBar } from '../../ui/ProgressBar';
import { Graph, type GraphActions } from './Graph';
import { ChatPanel } from './ChatPanel';
import { NodeCard } from './NodeCard';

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

/** Fields commit on blur: blur first, so a close or a save never drops what was just typed. */
function commitFocusedField() {
  (document.activeElement as HTMLElement | null)?.blur();
}

type PendingDelete = { id: string; kind: 'composite' | 'completed' } | null;
type Ask = 'discard' | 'conflict' | 'leave' | null;

export function ProjectPage({ id }: { id: string }) {
  const t = useT();
  const { view, error, store } = useProject(id);
  const [zoom, setZoom] = useState<string | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<PendingDelete>(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [ask, setAsk] = useState<Ask>(null);
  const leaving = useRef<((leave: boolean) => void) | null>(null);
  const [title, setTitle] = useSynced(view?.project.title ?? '');
  const current = useRef<HTMLElement>(null);
  // a composite deleted elsewhere (e.g. by the assistant) takes the view back to the top level
  const level = zoom !== null && view?.project.nodes.some((n) => n.id === zoom) ? zoom : null;

  const closeCard = useCallback(() => {
    const id = openId;
    setOpenId(null);
    // give focus back to the station whose card was open (N9)
    requestAnimationFrame(() =>
      document.querySelector<HTMLElement>(`.react-flow__node[data-id="${id}"]`)?.focus(),
    );
  }, [openId]);
  const latest = useRef(view);
  useEffect(() => {
    latest.current = view;
  }, [view]);

  const apply = useCallback(
    (operations: Operation[] | ((view: ProjectView | null) => Operation[])) =>
      store.apply(operations),
    [store],
  );

  const save = useCallback(
    async (force = false) => {
      commitFocusedField(); // queued before the save
      const ok = await store.save(force);
      if (!ok && store.getSnapshot().error?.code === 'revision_conflict') {
        store.clearError();
        setAsk('conflict');
      }
      return ok;
    },
    [store],
  );

  const discard = useCallback(async () => {
    if ((await store.discard()) === 'abandoned') void navigate('/', { force: true });
  }, [store]);

  const dirty = view?.dirty ?? false;
  useEffect(() => {
    if (!dirty) return;
    // in-app navigation asks first (UC10 AC2); closing the tab gets the browser's own prompt
    setLeaveGuard(
      () =>
        new Promise<boolean>((resolve) => {
          leaving.current = resolve;
          setAsk('leave');
        }),
    );
    const onUnload = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener('beforeunload', onUnload);
    return () => {
      setLeaveGuard(null);
      window.removeEventListener('beforeunload', onUnload);
    };
  }, [dirty]);

  async function answer(value: string) {
    setAsk(null);
    if (ask === 'discard' && value === 'discard') await discard();
    if (ask === 'conflict' && value === 'overwrite') await save(true);
    if (ask === 'conflict' && value === 'reload') await store.discard();
    if (ask === 'leave') {
      let leave = value === 'leave';
      if (value === 'save') leave = await save();
      if (leave && value === 'leave' && view?.base_revision === 0) await store.discard(); // never saved
      leaving.current?.(leave);
      leaving.current = null;
    }
  }

  const zoomTo = useCallback((target: string | null) => {
    withTransition(
      () => setZoom(target),
      () => current.current?.focus(), // MWG: route focus to the new level after the transition
    );
  }, []);

  const addNode = useCallback(
    async (parent: string | null) => {
      let nodeId = '';
      const ok = await apply((v) => {
        nodeId = `n${v?.project.next_node_seq ?? 1}`; // from the newest view (double click)
        return [{ op: 'add_node', node: { id: nodeId, parent_id: parent, title: t('node.new_title') } }];
      });
      if (ok) setOpenId(nodeId);
    },
    [apply, t],
  );

  const deleteNode = useCallback(
    (nodeId: string) => {
      const v = latest.current;
      const node = v?.project.nodes.find((n) => n.id === nodeId);
      if (!v || !node) return;
      if (v.nodes[nodeId]?.kind === 'composite') setPendingDelete({ id: nodeId, kind: 'composite' });
      else if (node.completed) setPendingDelete({ id: nodeId, kind: 'completed' });
      else void apply([{ op: 'delete_node', id: nodeId }]);
    },
    [apply],
  );

  const actions: GraphActions = useMemo(
    () => ({
      onZoom: zoomTo,
      onOpen: (nodeId) => {
        setDetailsOpen(false);
        setOpenId(nodeId);
      },
      onToggle: (nodeId) =>
        void apply((v) => {
          const node = v?.project.nodes.find((n) => n.id === nodeId);
          return node ? [{ op: 'set_completed', id: nodeId, completed: !node.completed }] : [];
        }),
      onConnect: (source, target) =>
        void apply([{ op: 'add_dependency', id: target, depends_on: source }]),
      onDeleteNode: deleteNode,
      onDeleteEdges: (edges) =>
        void apply(
          edges.map((e) => ({ op: 'remove_dependency', id: e.target, depends_on: e.source })),
        ),
    }),
    [zoomTo, apply, deleteNode],
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() === 's' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        void save();
        return;
      }
      // a modal dialog handles its own Esc
      if (e.key !== 'Escape' || document.querySelector('dialog:modal')) return;
      if (openId !== null || detailsOpen) commitFocusedField();
      if (openId !== null) closeCard();
      else if (detailsOpen) setDetailsOpen(false);
      else if (level !== null) zoomTo(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [level, openId, detailsOpen, zoomTo, save, closeCard]);

  if (!view) {
    return (
      <main className="page">
        {error ? (
          <p className="danger" role="alert">
            {errorText(t, error)}
          </p>
        ) : (
          <p>{t('app.loading')}</p>
        )}
        <Link to="/">{t('app.home')}</Link>
      </main>
    );
  }

  const project = view.project;
  const composite = level ? project.nodes.find((n) => n.id === level) : undefined;
  const levelEmpty = !project.nodes.some((n) => n.parent_id === level);
  const opened = openId ? project.nodes.find((n) => n.id === openId) : undefined;
  const openedInfo = openId ? view.nodes[openId] : undefined;
  const moveTargets = opened
    ? [
        ...(opened.parent_id !== null ? [{ parent: null, label: t('card.top_level') }] : []),
        ...project.nodes
          .filter((n) => n.parent_id === null && n.id !== opened.id && n.id !== opened.parent_id)
          .map((n) => ({ parent: n.id, label: n.title })),
      ]
    : [];

  return (
    <div className="project-layout">
      <header className="shell project-header">
        <Link to="/" className="shell-link home-link">
          <ArrowLeft size={16} aria-hidden="true" />
          <BrandMark size={24} />
          <span className="brand-name">Linea</span>
          <span className="visually-hidden">{t('app.home')}</span>
        </Link>
        <h1 className="title-field">
          <input
            aria-label={t('project.title')}
            value={title}
            required
            onChange={(e) => setTitle(e.target.value)}
            onBlur={() => {
              const value = title.trim();
              if (value && value !== project.title) {
                void apply([{ op: 'update_project', changes: { title: value } }]);
              } else setTitle(project.title);
            }}
          />
        </h1>
        <button
          type="button"
          className="on-shell"
          onClick={() => {
            setOpenId(null);
            setDetailsOpen(true);
          }}
        >
          {t('project.details')}
        </button>
        <ProgressBar progress={view.progress} label={t('progress.label')} />
        {view.dirty && (
          <span className="unsaved">{t('draft.unsaved')}</span>
        )}
        <button
          type="button"
          className="on-shell"
          disabled={!view.dirty}
          onClick={() => setAsk('discard')}
        >
          {t('draft.discard')}
        </button>
        <button
          type="button"
          className="primary on-shell"
          disabled={!view.dirty}
          onClick={() => void save()}
        >
          {t('action.save')}
        </button>
      </header>
      <nav aria-label={t('graph.breadcrumb')} className={`breadcrumb ${composite ? 'is-inner' : ''}`}>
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
        {!levelEmpty && (
          <button type="button" onClick={() => void addNode(level)}>
            <Plus size={16} aria-hidden="true" />
            {t('graph.add')}
          </button>
        )}
      </nav>
      {error && (
        <div className="alert" role="alert">
          <span>{errorText(t, error)}</span>
          <button type="button" onClick={() => store.clearError()}>
            {t('action.dismiss')}
          </button>
        </div>
      )}
      <div className="project-body">
      <section className="canvas" aria-label={t('graph.canvas')}>
        {levelEmpty ? (
          <div className="empty-level">
            <p>{t('graph.empty')}</p>
            <button type="button" onClick={() => void addNode(level)}>
              <Plus size={16} aria-hidden="true" />
              {t('graph.add_first')}
            </button>
          </div>
        ) : (
          <Graph key={level ?? 'root'} view={view} parent={level} actions={actions} />
        )}
      </section>
      {opened && openedInfo && (
        <NodeCard
          key={opened.id}
          node={opened}
          info={openedInfo}
          targets={moveTargets}
          siblings={project.nodes
            .filter((n) => n.parent_id === opened.parent_id && n.id !== opened.id)
            .map((n) => ({ id: n.id, title: n.title }))}
          apply={apply}
          onClose={closeCard}
          onZoom={() => {
            setOpenId(null);
            zoomTo(opened.id);
          }}
          onDelete={() => deleteNode(opened.id)}
          onSplit={() => {
            zoomTo(opened.id);
            void addNode(opened.id);
          }}
        />
      )}
      {detailsOpen && (
        <ProjectDetails project={project} apply={apply} onClose={() => setDetailsOpen(false)} />
      )}
      <ChatPanel view={view} store={store} />
      </div>
      <ChoiceDialog
        open={ask === 'discard'}
        title={t('draft.discard_title')}
        choices={[
          { value: 'cancel', label: t('action.cancel') },
          { value: 'discard', label: t('draft.discard'), danger: true },
        ]}
        onClose={(value) => void answer(value)}
      >
        <p>{t(view.base_revision === 0 ? 'draft.discard_new_body' : 'draft.discard_body')}</p>
      </ChoiceDialog>
      <ChoiceDialog
        open={ask === 'conflict'}
        title={t('draft.conflict_title')}
        choices={[
          { value: 'cancel', label: t('action.cancel') },
          { value: 'reload', label: t('draft.reload') },
          { value: 'overwrite', label: t('draft.overwrite'), danger: true },
        ]}
        onClose={(value) => void answer(value)}
      >
        <p>{t('draft.conflict_body')}</p>
      </ChoiceDialog>
      <ChoiceDialog
        open={ask === 'leave'}
        title={t('draft.leave_title')}
        choices={[
          { value: 'stay', label: t('draft.stay') },
          { value: 'leave', label: t('draft.leave'), danger: true },
          { value: 'save', label: t('draft.save_and_leave') },
        ]}
        onClose={(value) => void answer(value)}
      >
        <p>{t(view.base_revision === 0 ? 'draft.leave_new_body' : 'draft.leave_body')}</p>
      </ChoiceDialog>
      <ChoiceDialog
        open={pendingDelete !== null}
        title={t(pendingDelete?.kind === 'completed' ? 'delete.completed_title' : 'delete.composite_title')}
        choices={[
          { value: 'cancel', label: t('action.cancel') },
          { value: 'delete', label: t('action.delete'), danger: true },
        ]}
        onClose={(value) => {
          if (value === 'delete' && pendingDelete) {
            if (openId === pendingDelete.id) setOpenId(null);
            void apply([{ op: 'delete_node', id: pendingDelete.id }]);
          }
          setPendingDelete(null);
        }}
      >
        <p>{t(pendingDelete?.kind === 'completed' ? 'delete.completed_body' : 'delete.composite_body')}</p>
      </ChoiceDialog>
    </div>
  );
}
