// Minimal History API router: four screens do not need a library.
import { useSyncExternalStore } from 'react';

export type Route =
  | { name: 'home' }
  | { name: 'project'; id: string }
  | { name: 'settings' }
  | { name: 'onboarding' }
  | { name: 'not_found' };

export function parseRoute(pathname: string): Route {
  if (pathname === '/' || pathname === '') return { name: 'home' };
  if (pathname === '/settings') return { name: 'settings' };
  if (pathname === '/onboarding') return { name: 'onboarding' };
  const project = /^\/projects\/([^/]+)$/.exec(pathname);
  if (project?.[1]) return { name: 'project', id: decodeURIComponent(project[1]) };
  return { name: 'not_found' };
}

const EVENT = 'planner:navigate';
let leaveGuard: (() => Promise<boolean>) | null = null;

/** While set, in-app navigation asks it first (unsaved changes, UC10). */
export function setLeaveGuard(guard: (() => Promise<boolean>) | null) {
  leaveGuard = guard;
}

export async function navigate(path: string, { replace = false, force = false } = {}) {
  if (!force && leaveGuard && !(await leaveGuard())) return;
  if (replace) history.replaceState(null, '', path);
  else history.pushState(null, '', path);
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(callback: () => void) {
  window.addEventListener('popstate', callback);
  window.addEventListener(EVENT, callback);
  return () => {
    window.removeEventListener('popstate', callback);
    window.removeEventListener(EVENT, callback);
  };
}

const getPath = () => window.location.pathname;

export function useRoute(): Route {
  return parseRoute(useSyncExternalStore(subscribe, getPath));
}
