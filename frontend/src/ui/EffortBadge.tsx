import type { Effort } from '../api/types';
import { useT } from '../i18n/i18n';

/** Traffic-light dot plus its label: never colour alone (N9). */
export function EffortBadge({ effort }: { effort: Effort }) {
  const t = useT();
  return (
    <span className={`effort effort-${effort}`} title={t('effort.title')}>
      <span className="effort-dot" aria-hidden="true" />
      {t(`effort.${effort}`)}
    </span>
  );
}
