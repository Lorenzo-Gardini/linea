import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import { ApiError } from '../../api/client';
import type { ProjectStore } from '../../api/store';
import type { ChangeSummary, ProjectView } from '../../api/types';
import { useT } from '../../i18n/i18n';
import { errorText } from '../../ui/errors';
import { Link } from '../../ui/Link';

function summaryText(t: ReturnType<typeof useT>, summary: ChangeSummary) {
  return (['added', 'modified', 'deleted'] as const)
    .filter((kind) => summary[kind] > 0)
    .map((kind) => t(`chat.summary_${kind}`, { count: summary[kind] }))
    .join('  ·  '); // plain text in the live region; spacing is doubled for the font's tight middle dot
}

export function ChatPanel({ view, store }: { view: ProjectView; store: ProjectStore }) {
  const t = useT();
  const id = useId();
  const input = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLLIElement>(null);
  // a drawer over the canvas on narrow windows: closed until asked for
  const [open, setOpen] = useState(() => !window.matchMedia('(max-width: 1000px)').matches);
  const [text, setText] = useState('');
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [summary, setSummary] = useState<{ at: number; text: string } | null>(null);
  const abort = useRef<AbortController | null>(null);
  const messages = view.project.chat;

  useEffect(() => {
    // a new, empty project starts in the chat (UC3 AC1)
    if (view.project.nodes.length === 0 && messages.length === 0) input.current?.focus();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only on first render
  }, []);

  useEffect(() => {
    // braces matter: scrollIntoView returns a Promise in recent browsers, not a cleanup function
    end.current?.scrollIntoView({ block: 'end' });
  }, [messages.length, pending]);

  async function send(event?: FormEvent) {
    event?.preventDefault();
    const message = text.trim();
    if (!message || pending !== null) return;
    setPending(message);
    setText('');
    setError(null);
    const controller = new AbortController();
    abort.current = controller;
    try {
      const result = await store.chat(message, controller.signal);
      if (result) {
        setSummary({ at: result.view.project.chat.length - 1, text: summaryText(t, result.summary) });
      } else {
        const failure = store.getSnapshot().error;
        store.clearError();
        setError(failure);
        if (failure?.code === 'llm_not_configured') setText(message); // never sent: keep it
        else await store.load(); // the message is in the chat (wiki 05 § Chat data flow)
      }
    } catch (e) {
      if (!(e instanceof DOMException && e.name === 'AbortError')) throw e;
      await store.load(); // cancelled: the message stays, nothing was applied
    } finally {
      abort.current = null;
      setPending(null);
    }
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void send();
    }
  }

  return (
    <aside className={`chat ${open ? '' : 'is-collapsed'}`} aria-label={t('chat.title')}>
      <div className="chat-head">
        {open && <h2>{t('chat.title')}</h2>}
        <button
          type="button"
          className="quiet small"
          aria-expanded={open}
          aria-controls={`${id}-body`}
          onClick={() => setOpen(!open)}
        >
          {open ? t('chat.hide') : t('chat.show')}
        </button>
      </div>
      <div id={`${id}-body`} className="chat-body" hidden={!open}>
        <ol className="chat-messages" aria-live="polite">
          {messages.length === 0 && pending === null && <li className="chat-empty">{t('chat.empty')}</li>}
          {messages.map((m, i) => (
            <li key={`${i}-${m.created_at}`} className={`chat-message from-${m.role}`}>
              <span className="visually-hidden">{t(`chat.role_${m.role}`)}: </span>
              {m.content}
              {summary?.at === i && summary.text && <p className="chat-summary">{summary.text}</p>}
            </li>
          ))}
          {pending !== null && (
            <>
              <li className="chat-message from-user">{pending}</li>
              <li className="chat-thinking">
                <span role="status">{t('chat.thinking')}</span>
                <button type="button" onClick={() => abort.current?.abort()}>
                  {t('action.cancel')}
                </button>
              </li>
            </>
          )}
          <li ref={end} aria-hidden="true" />
        </ol>
        {error && (
          <div role="alert" className="alert">
            <span>{errorText(t, error)}</span>
            {error.code === 'llm_not_configured' && <Link to="/settings">{t('settings.title')}</Link>}
          </div>
        )}
        <form className="chat-form" onSubmit={(e) => void send(e)}>
          <label htmlFor={`${id}-input`}>{t('chat.message')}</label>
          <textarea
            id={`${id}-input`}
            ref={input}
            rows={3}
            value={text}
            placeholder={t('chat.placeholder')}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={onKeyDown}
          />
          <button type="submit" className="primary" disabled={pending !== null || !text.trim()}>
            {t('chat.send')}
          </button>
        </form>
      </div>
    </aside>
  );
}
