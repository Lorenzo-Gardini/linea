import { TriangleAlert, X } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';
import { useSynced } from '../../ui/useSynced';
import type { Effort, NodeChanges, NodeView, Operation, PlanNode, Timing } from '../../api/types';
import { useT } from '../../i18n/i18n';
import { ProgressBar } from '../../ui/ProgressBar';

const EFFORTS: Effort[] = ['low', 'medium', 'high'];

export function NodeCard(props: {
  node: PlanNode;
  info: NodeView;
  targets: { parent: string | null; label: string }[];
  siblings: { id: string; title: string }[];
  apply: (operations: Operation[]) => Promise<boolean>;
  onSplit: () => void;
  onDelete: () => void;
  onZoom: () => void;
  onClose: () => void;
}) {
  const t = useT();
  const id = useId();
  const ref = useRef<HTMLDialogElement>(null);
  const titleRef = useRef<HTMLInputElement>(null);
  const latest = useRef(props.node); // the server's newest value, for reverting a refused change
  useEffect(() => {
    latest.current = props.node;
  }, [props.node]);
  const { node, info, targets, siblings, apply, onSplit, onDelete, onZoom, onClose } = props;
  const activity = info.kind === 'activity';
  const [title, setTitle] = useSynced(node.title);
  const [description, setDescription] = useSynced(node.description);
  const [doneWhen, setDoneWhen] = useSynced(node.done_when);
  const [relevance, setRelevance] = useSynced(node.relevance);
  const [timingKind, setTimingKind] = useSynced(node.timing.kind);
  const [date, setDate] = useSynced(node.timing.kind === 'deadline' ? node.timing.date : '');
  const [cadence, setCadence] = useSynced(node.timing.kind === 'cadence' ? node.timing.text : '');
  const [effortValue, setEffort] = useSynced(node.effort);
  const [completed, setCompleted] = useSynced(node.completed);
  const [dependsOn, setDependsOn] = useSynced(node.depends_on);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    // non-modal (MWG rule 2): the user keeps working on the graph while the card is open
    if (!ref.current?.open) ref.current?.show();
    titleRef.current?.focus(); // after show(): autoFocus would run while the dialog is closed
  }, []);

  const update = (changes: NodeChanges) => apply([{ op: 'update_node', id: node.id, changes }]);
  const commit = <K extends keyof NodeChanges>(field: K, value: NodeChanges[K]) => {
    if (value !== node[field]) void update({ [field]: value });
  };
  const commitTiming = (timing: Timing | null) => {
    if (timing && JSON.stringify(timing) !== JSON.stringify(node.timing)) void update({ timing });
  };

  return (
    <dialog ref={ref} className="node-card" aria-labelledby={`${id}-heading`}>
      <header className="node-card-header">
        <h2 id={`${id}-heading`}>{t(activity ? 'card.activity' : 'card.composite')}</h2>
        <button type="button" className="quiet" onClick={onClose}>
          <X size={16} aria-hidden="true" />
          {t('action.close')}
        </button>
      </header>
      <div className="field">
        <label htmlFor={`${id}-title`}>{t('card.title')}</label>
        <input
          id={`${id}-title`}
          ref={titleRef}
          required
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          onBlur={() => (title.trim() ? commit('title', title.trim()) : setTitle(node.title))}
        />
      </div>
      <div className="field">
        <label htmlFor={`${id}-description`}>{t('card.description')}</label>
        <textarea
          id={`${id}-description`}
          rows={3}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          onBlur={() => commit('description', description)}
        />
      </div>
      <div className="field">
        <label htmlFor={`${id}-done`}>{t('card.done_when')}</label>
        <p id={`${id}-done-hint`} className="field-note">
          {t('card.done_when_hint')}
        </p>
        <textarea
          id={`${id}-done`}
          rows={2}
          value={doneWhen}
          aria-describedby={`${id}-done-hint ${id}-done-warning`}
          onChange={(e) => setDoneWhen(e.target.value)}
          onBlur={() => commit('done_when', doneWhen)}
        />
        {activity && !node.done_when.trim() && (
          <p id={`${id}-done-warning`} className="plan-node-warning">
            <TriangleAlert size={14} aria-hidden="true" />
            {t('node.not_verifiable')}
          </p>
        )}
      </div>
      <div className="field">
        <label htmlFor={`${id}-relevance`}>{t('card.relevance')}</label>
        <input
          id={`${id}-relevance`}
          value={relevance}
          onChange={(e) => setRelevance(e.target.value)}
          onBlur={() => commit('relevance', relevance)}
        />
      </div>
      <fieldset className="effort-picker">
        <legend>{t('effort.title')}</legend>
        {EFFORTS.map((effort) => (
          <label key={effort} className={`effort effort-${effort}`}>
            <input
              type="radio"
              name={`${id}-effort`}
              value={effort}
              checked={effortValue === effort}
              onChange={() => {
                setEffort(effort);
                void update({ effort }).then((ok) => ok || setEffort(latest.current.effort));
              }}
            />
            <span className="effort-dot" aria-hidden="true" />
            {t(`effort.${effort}`)}
          </label>
        ))}
      </fieldset>
      <div className="field">
        <label htmlFor={`${id}-timing`}>{t('card.timing')}</label>
        <select
          id={`${id}-timing`}
          value={timingKind}
          onChange={(e) => {
            const kind = e.target.value as Timing['kind'];
            setTimingKind(kind);
            if (kind === 'none') commitTiming({ kind });
          }}
        >
          <option value="none">{t('timing.none')}</option>
          <option value="deadline">{t('timing.deadline')}</option>
          <option value="cadence">{t('timing.cadence')}</option>
        </select>
        {timingKind === 'deadline' && (
          <input
            type="date"
            aria-label={t('timing.deadline')}
            value={date}
            onChange={(e) => setDate(e.target.value)}
            onBlur={() => date && commitTiming({ kind: 'deadline', date })}
          />
        )}
        {timingKind === 'cadence' && (
          <input
            aria-label={t('timing.cadence')}
            placeholder={t('timing.cadence_placeholder')}
            value={cadence}
            onChange={(e) => setCadence(e.target.value)}
            onBlur={() => cadence.trim() && commitTiming({ kind: 'cadence', text: cadence.trim() })}
          />
        )}
      </div>
      {activity ? (
        <div className="field">
          <label className="checkbox">
            <input
              type="checkbox"
              checked={completed}
              onChange={(e) => {
                const value = e.target.checked;
                setCompleted(value);
                setNotice(value && info.status === 'waiting' ? t('card.waiting_notice') : '');
                void apply([{ op: 'set_completed', id: node.id, completed: value }]).then(
                  (ok) => ok || setCompleted(latest.current.completed),
                );
              }}
            />
            {t('status.completed')}
          </label>
          <p role="status" className="field-note">
            {notice}
          </p>
        </div>
      ) : (
        <div className="field">
          <ProgressBar progress={info.progress} label={t('progress.label')} />
          <button type="button" onClick={onZoom}>
            {t('card.open_inner')}
          </button>
        </div>
      )}
      <div className="node-card-actions">
        {activity && node.parent_id === null && (
          <button type="button" onClick={onSplit}>
            {t('card.split')}
          </button>
        )}
        {activity && targets.length > 0 && (
          <>
            <button type="button" popoverTarget={`${id}-move`}>
              {t('card.move')}
            </button>
            <div id={`${id}-move`} popover="auto" className="menu">
              {targets.map((target) => (
                <button
                  key={target.parent ?? 'top'}
                  type="button"
                  onClick={(e) => {
                    (e.currentTarget.parentElement as HTMLElement).hidePopover();
                    void apply([{ op: 'move_node', id: node.id, parent_id: target.parent }]);
                  }}
                >
                  {target.label}
                </button>
              ))}
            </div>
          </>
        )}
        {siblings.length > 0 && (
          <>
            <button type="button" popoverTarget={`${id}-deps`}>
              {t('card.depends_on')}
            </button>
            <fieldset id={`${id}-deps`} popover="auto" className="menu">
              <legend>{t('card.depends_on_legend', { title: node.title })}</legend>
              {siblings.map((sibling) => (
                <label key={sibling.id} className="checkbox">
                  <input
                    type="checkbox"
                    checked={dependsOn.includes(sibling.id)}
                    onChange={(e) => {
                      const on = e.target.checked;
                      setDependsOn(on ? [...dependsOn, sibling.id] : dependsOn.filter((d) => d !== sibling.id));
                      void apply([
                        { op: on ? 'add_dependency' : 'remove_dependency', id: node.id, depends_on: sibling.id },
                      ]).then((ok) => ok || setDependsOn(latest.current.depends_on));
                    }}
                  />
                  {sibling.title}
                </label>
              ))}
            </fieldset>
          </>
        )}
        <button type="button" className="danger-button" onClick={onDelete}>
          {t('action.delete')}
        </button>
      </div>
    </dialog>
  );
}
