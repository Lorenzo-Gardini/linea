import type { Progress } from '../api/types';
import { useT } from '../i18n/i18n';

const MAX_STOPS = 12;

/** A middle-dot separator with explicit spacing (the font sets the bare glyph too tight). */
export function Sep() {
  return (
    <span className="sep" aria-hidden="true">
      ·
    </span>
  );
} // beyond this the stations would touch: draw the line only

/**
 * Progress as a stretch of line: one station per activity, filled as they are completed,
 * plus the text "2/12 · 21 %" (the percent is effort-weighted, wiki 03). Never colour alone (N9).
 */
export function ProgressBar(props: { progress: Progress; label: string; tone?: 'top' | 'inner' }) {
  const t = useT();
  const { progress, label, tone = 'top' } = props;
  const text = t('progress.summary', { ...progress });
  const stops = progress.total <= MAX_STOPS ? progress.total : 0;
  // the line is coloured up to the last completed station (or by ratio when stations are not drawn)
  const ratio =
    stops >= 2
      ? Math.max(0, progress.done - 1) / (stops - 1)
      : progress.total
        ? progress.done / progress.total
        : 0;
  return (
    <div
      className={`line-meter tone-${tone}`}
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={progress.percent}
      aria-valuetext={text}
    >
      <span className="line-meter-track" aria-hidden="true">
        <span className="line-meter-fill" style={{ inlineSize: `${ratio * 100}%` }} />
        {Array.from({ length: stops }, (_, i) => (
          <span
            key={i}
            className={`line-meter-stop ${i < progress.done ? 'is-done' : ''}`}
            style={{ insetInlineStart: stops === 1 ? '50%' : `${(i / (stops - 1)) * 100}%` }}
          />
        ))}
      </span>
      <span className="line-meter-text" aria-hidden="true">
        {t('progress.fraction', { ...progress })} <Sep /> {t('progress.percent', { ...progress })}
      </span>
    </div>
  );
}
