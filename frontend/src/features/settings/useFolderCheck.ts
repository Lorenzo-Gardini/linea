import { useState } from 'react';
import { api } from '../../api/client';
import type { FolderCheck } from '../../api/types';

export type FolderStatus = 'idle' | 'missing' | 'not_writable' | 'ready' | 'invalid';

/** Server-side folder validation (UC1 AC2–AC3): `~` is expanded by the server. */
export function useFolderCheck() {
  const [status, setStatus] = useState<FolderStatus>('idle');
  const [message, setMessage] = useState('');

  async function check(path: string, create = false): Promise<FolderCheck | null> {
    try {
      const result = await api.post<FolderCheck>('/settings/validate-folder', { path, create });
      setStatus(!result.exists ? 'missing' : result.writable ? 'ready' : 'not_writable');
      return result;
    } catch (e) {
      setStatus('invalid');
      setMessage(e instanceof Error ? e.message : '');
      return null;
    }
  }

  return { status, message, check, reset: () => setStatus('idle') };
}
