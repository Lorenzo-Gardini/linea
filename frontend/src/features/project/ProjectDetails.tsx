import { X } from 'lucide-react';
import { useEffect, useId, useRef } from 'react';
import type { Operation, Project } from '../../api/types';
import { useT } from '../../i18n/i18n';
import { useSynced } from '../../ui/useSynced';

/** Goal and context of the project, edited by hand (UC3 AC7); non-modal like the node card. */
export function ProjectDetails(props: {
  project: Project;
  apply: (operations: Operation[]) => Promise<boolean>;
  onClose: () => void;
}) {
  const t = useT();
  const id = useId();
  const ref = useRef<HTMLDialogElement>(null);
  const goalRef = useRef<HTMLTextAreaElement>(null);
  const { project, apply, onClose } = props;
  const [goal, setGoal] = useSynced(project.goal);
  const [context, setContext] = useSynced(project.context);
  useEffect(() => {
    if (!ref.current?.open) ref.current?.show();
    goalRef.current?.focus();
  }, []);
  const commit = (field: 'goal' | 'context', value: string) => {
    if (value !== project[field]) void apply([{ op: 'update_project', changes: { [field]: value } }]);
  };
  return (
    <dialog ref={ref} className="node-card" aria-labelledby={`${id}-heading`}>
      <header className="node-card-header">
        <h2 id={`${id}-heading`}>{t('project.details')}</h2>
        <button type="button" className="quiet" onClick={onClose}>
          <X size={16} aria-hidden="true" />
          {t('action.close')}
        </button>
      </header>
      <div className="field">
        <label htmlFor={`${id}-goal`}>{t('project.goal')}</label>
        <textarea
          id={`${id}-goal`}
          rows={4}
          ref={goalRef}
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
          onBlur={() => commit('goal', goal)}
        />
      </div>
      <div className="field">
        <label htmlFor={`${id}-context`}>{t('project.context')}</label>
        <p id={`${id}-context-hint`} className="field-note">
          {t('project.context_hint')}
        </p>
        <textarea
          id={`${id}-context`}
          rows={8}
          value={context}
          aria-describedby={`${id}-context-hint`}
          onChange={(e) => setContext(e.target.value)}
          onBlur={() => commit('context', context)}
        />
      </div>
    </dialog>
  );
}
