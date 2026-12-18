import { useState } from 'react';

/** Local editing state that follows the server value when it changes (React: adjust state on prop change). */
export function useSynced<T>(value: T): [T, (next: T) => void] {
  const [state, setState] = useState(value);
  const [previous, setPrevious] = useState(value);
  if (value !== previous) {
    setPrevious(value);
    setState(value);
  }
  return [state, setState];
}
