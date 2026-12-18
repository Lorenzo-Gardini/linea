import type { Status } from '../api/types';
import { useT } from '../i18n/i18n';

const ICONS: Record<Status, string> = { completed: '✓', ready: '▶', waiting: '⏸' };

export function StatusIcon({ status }: { status: Status }) {
  const t = useT();
  return (
    <span className={`status status-${status}`}>
      <span aria-hidden="true">{ICONS[status]}</span> {t(`status.${status}`)}
    </span>
  );
}
