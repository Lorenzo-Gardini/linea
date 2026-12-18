import type { ReactNode } from 'react';
import { Brand } from './Brand';

/** The signage band shared by home, settings and onboarding. */
export function AppHeader({ children }: { children?: ReactNode }) {
  return (
    <header className="shell">
      <Brand />
      <div className="shell-actions">{children}</div>
    </header>
  );
}
