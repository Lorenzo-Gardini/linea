import { Check, Hourglass, MapPin, type LucideIcon } from 'lucide-react';
import type { Status } from '../api/types';
import { useT } from '../i18n/i18n';

const ICONS: Record<Status, LucideIcon> = { completed: Check, ready: MapPin, waiting: Hourglass };

/** Icon plus label: "Ready" is the "you are here" marker of the line. */
export function StatusIcon({ status }: { status: Status }) {
  const t = useT();
  const Icon = ICONS[status];
  return (
    <span className={`status status-${status}`}>
      <Icon size={13} strokeWidth={2.5} aria-hidden="true" />
      {t(`status.${status}`)}
    </span>
  );
}
