import { useId, useState, type FormEvent } from 'react';
import { api } from '../../api/client';
import { useT } from '../../i18n/i18n';
import { useSettings } from '../../settings';
import { errorText } from '../../ui/errors';
import { AppHeader } from '../../ui/AppHeader';
import { Link } from '../../ui/Link';
import { FolderStatusLine } from './FolderStatusLine';
import { LlmFields, SourceNote, llmForm, llmPatch, readOnly } from './LlmFields';
import { useFolderCheck } from './useFolderCheck';

type TestResult = { ok: true; reply: string } | { ok: false; error: string };

export function SettingsPage() {
  const t = useT();
  const id = useId();
  const { settings, update } = useSettings();
  const [folder, setFolder] = useState(settings.projects_dir.value ?? '');
  const [language, setLanguage] = useState(settings.language.value ?? '');
  const [llm, setLlm] = useState(() => llmForm(settings));
  const folderCheck = useFolderCheck();
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [test, setTest] = useState<TestResult | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setMessage('');
    setError('');
    const patch: Record<string, unknown> = llmPatch(settings, llm);
    if (folder !== (settings.projects_dir.value ?? '') && !readOnly(settings.projects_dir)) {
      const result = await folderCheck.check(folder);
      if (!result?.exists || !result.writable) return;
      patch.projects_dir = result.path;
    }
    if (language !== (settings.language.value ?? '') && !readOnly(settings.language)) {
      patch.language = language || null;
    }
    try {
      await update(patch);
      setLlm((form) => ({ ...form, keys: {} }));
      setMessage(t('settings.saved'));
    } catch (e) {
      setError(errorText(t, e));
    }
  }

  async function testConnection() {
    setTest(null);
    setTest(await api.post<TestResult>('/settings/test-llm'));
  }

  return (
    <main className="screen">
      <AppHeader>
        <Link to="/" className="shell-link">
          {t('app.home')}
        </Link>
      </AppHeader>
      <div className="page-head narrow">
        <h1>{t('settings.title')}</h1>
      </div>
      <div className="narrow">
      <form onSubmit={save}>
        <fieldset>
          <legend>{t('settings.storage')}</legend>
          <div className="field">
            <label htmlFor={`${id}-folder`}>{t('folder.label')}</label>
            <input
              id={`${id}-folder`}
              required
              value={folder}
              disabled={readOnly(settings.projects_dir)}
              aria-describedby={`${id}-folder-status ${id}-folder-note`}
              onChange={(e) => {
                setFolder(e.target.value);
                folderCheck.reset();
              }}
            />
            <SourceNote id={`${id}-folder-note`} view={settings.projects_dir} />
            <FolderStatusLine
              id={`${id}-folder-status`}
              status={folderCheck.status}
              message={folderCheck.message}
              onCreate={() => void folderCheck.check(folder, true)}
            />
            <p className="field-note">{t('settings.folder_hint')}</p>
          </div>
        </fieldset>
        <fieldset>
          <legend>{t('settings.appearance')}</legend>
          <div className="field">
            <label htmlFor={`${id}-language`}>{t('settings.language')}</label>
            <select
              id={`${id}-language`}
              value={language}
              disabled={readOnly(settings.language)}
              onChange={(e) => setLanguage(e.target.value)}
            >
              <option value="">{t('settings.language_auto')}</option>
              <option value="en">English</option>
              <option value="it">Italiano</option>
            </select>
            <SourceNote id={`${id}-language-note`} view={settings.language} />
          </div>
        </fieldset>
        <fieldset>
          <legend>{t('settings.assistant')}</legend>
          <LlmFields settings={settings} form={llm} onChange={setLlm} />
          <button type="button" onClick={() => void testConnection()}>
            {t('settings.test')}
          </button>
          <p role="status">
            {test?.ok === true && t('settings.test_ok')}
            {test?.ok === false && (
              <span className="danger">{t('settings.test_failed', { error: test.error })}</span>
            )}
          </p>
        </fieldset>
        {error && <p className="danger">{error}</p>}
        <p role="status">{message}</p>
        <button type="submit" className="primary">
          {t('action.save')}
        </button>
      </form>
      <p className="field-note">{t('settings.file', { path: settings.settings_path })}</p>
      </div>
    </main>
  );
}
