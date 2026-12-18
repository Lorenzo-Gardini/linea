import type { Progress } from '../api/types';
import { useT } from '../i18n/i18n';

/** Native <progress> plus the text "2/12 · 21 %" (never colour alone, N9). */
export function ProgressBar({ progress, label }: { progress: Progress; label: string }) {
  const t = useT();
  return (
    <div className="progress">
      <progress value={progress.percent} max={100} aria-label={label} />
      <span>{t('progress.summary', { ...progress })}</span>
    </div>
  );
}
