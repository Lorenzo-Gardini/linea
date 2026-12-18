import { useId, useState, type FormEvent } from 'react';
import { useT } from '../../i18n/i18n';
import { navigate } from '../../router';
import { useSettings } from '../../settings';
import { AppHeader } from '../../ui/AppHeader';
import { errorText } from '../../ui/errors';
import { FolderStatusLine } from '../settings/FolderStatusLine';
import { LlmFields, llmForm, llmPatch } from '../settings/LlmFields';
import { useFolderCheck } from '../settings/useFolderCheck';

export function Onboarding() {
  const t = useT();
  const id = useId();
  const { settings, update } = useSettings();
  const [step, setStep] = useState<'folder' | 'llm'>(settings.needs_onboarding ? 'folder' : 'llm');
  const [folder, setFolder] = useState('~/Documents/Planner');
  const folderCheck = useFolderCheck();
  const [llm, setLlm] = useState(() => llmForm(settings));
  const [error, setError] = useState('');

  async function submitFolder(event: FormEvent) {
    event.preventDefault();
    const result = await folderCheck.check(folder);
    if (!result?.exists || !result.writable) return;
    try {
      await update({ projects_dir: result.path });
      setStep('llm');
    } catch (e) {
      setError(errorText(t, e));
    }
  }

  async function submitLlm(event: FormEvent) {
    event.preventDefault();
    try {
      await update(llmPatch(settings, llm));
      void navigate('/', { replace: true });
    } catch (e) {
      setError(errorText(t, e));
    }
  }

  if (step === 'folder') {
    return (
      <main className="screen">
        <AppHeader />
        <div className="narrow onboarding">
        <h1>{t('onboarding.title')}</h1>
        <p>{t('onboarding.folder_intro')}</p>
        <form onSubmit={submitFolder}>
          <div className="field">
            <label htmlFor={`${id}-folder`}>{t('folder.label')}</label>
            <input
              id={`${id}-folder`}
              required
              value={folder}
              aria-describedby={`${id}-folder-status`}
              onChange={(e) => {
                setFolder(e.target.value);
                folderCheck.reset();
              }}
            />
            <FolderStatusLine
              id={`${id}-folder-status`}
              status={folderCheck.status}
              message={folderCheck.message}
              onCreate={() => void folderCheck.check(folder, true)}
            />
          </div>
          {error && <p className="danger">{error}</p>}
          <button type="submit" className="primary">
            {t('onboarding.continue')}
          </button>
        </form>
        </div>
      </main>
    );
  }

  return (
    <main className="screen">
      <AppHeader />
      <div className="narrow onboarding">
      <h1>{t('onboarding.llm_title')}</h1>
      <p>{t('onboarding.llm_intro')}</p>
      <form onSubmit={submitLlm}>
        <LlmFields settings={settings} form={llm} onChange={setLlm} />
        {error && <p className="danger">{error}</p>}
        <div className="actions">
          <button type="button" onClick={() => void navigate('/', { replace: true })}>
            {t('onboarding.skip')}
          </button>
          <button type="submit" className="primary">
            {t('action.save')}
          </button>
        </div>
      </form>
      </div>
    </main>
  );
}
