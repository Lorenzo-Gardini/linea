import { Link } from './Link';

/** The Linea mark: a short line with three stations. Own drawing, no transit operator's logo. */
export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg className="brand-mark" width={size} height={size * 0.5} viewBox="0 0 56 28" aria-hidden="true">
      <path d="M6 14H50" stroke="var(--line-top)" strokeWidth="6" strokeLinecap="round" />
      <circle cx="8" cy="14" r="6" fill="var(--done)" stroke="currentColor" strokeWidth="2.5" />
      <circle cx="28" cy="14" r="6" fill="var(--here)" stroke="currentColor" strokeWidth="2.5" />
      <circle cx="48" cy="14" r="6" fill="var(--shell)" stroke="currentColor" strokeWidth="2.5" />
    </svg>
  );
}

export function Brand() {
  return (
    <Link to="/" className="brand">
      <BrandMark />
      <span className="brand-name">Linea</span>
    </Link>
  );
}
