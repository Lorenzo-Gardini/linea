import { useId } from 'react';
import { PROVIDERS, type Provider, type SettingsView, type SourcedView } from '../../api/types';
import { useT } from '../../i18n/i18n';

export interface LlmForm {
  provider: string;
  model: string;
  base_url: string;
  keys: Partial<Record<Provider, string>>;
}

export const PROVIDER_LABEL: Record<Provider, string> = {
  anthropic: 'Anthropic',
  openai: 'OpenAI',
  google: 'Google',
  xai: 'xAI',
  local: 'Local',
};

export function llmForm(settings: SettingsView): LlmForm {
  return {
    provider: settings.provider.value ?? '',
    model: settings.model.value ?? '',
    base_url: settings.base_url.value ?? '',
    keys: {},
  };
}

export function readOnly(view: SourcedView) {
  return view.source === 'cli' || view.source === 'env';
}

export function SourceNote({ id, view }: { id: string; view: SourcedView }) {
  const t = useT();
  if (!readOnly(view)) return null;
  return (
    <p id={id} className="field-note">
      {t(`source.${view.source}`)}
    </p>
  );
}

export function LlmFields(props: {
  settings: SettingsView;
  form: LlmForm;
  onChange: (form: LlmForm) => void;
}) {
  const t = useT();
  const id = useId();
  const { settings, form, onChange } = props;
  const provider = form.provider as Provider | '';
  return (
    <>
      <div className="field">
        <label htmlFor={`${id}-provider`}>{t('llm.provider')}</label>
        <select
          id={`${id}-provider`}
          value={form.provider}
          disabled={readOnly(settings.provider)}
          aria-describedby={`${id}-provider-note`}
          onChange={(e) => onChange({ ...form, provider: e.target.value })}
        >
          <option value="">{t('llm.provider_none')}</option>
          {PROVIDERS.map((p) => (
            <option key={p} value={p}>
              {p === 'local' ? t('llm.provider_local') : PROVIDER_LABEL[p]}
            </option>
          ))}
        </select>
        <SourceNote id={`${id}-provider-note`} view={settings.provider} />
      </div>
      <div className="field">
        <label htmlFor={`${id}-model`}>{t('llm.model')}</label>
        <input
          id={`${id}-model`}
          value={form.model}
          disabled={readOnly(settings.model)}
          aria-describedby={`${id}-model-note`}
          onChange={(e) => onChange({ ...form, model: e.target.value })}
        />
        <SourceNote id={`${id}-model-note`} view={settings.model} />
      </div>
      {provider === 'local' && (
        <div className="field">
          <label htmlFor={`${id}-base`}>{t('llm.base_url')}</label>
          <p className="field-note">{t('llm.base_url_hint')}</p>
          <input
            id={`${id}-base`}
            type="url"
            value={form.base_url}
            placeholder="http://localhost:1234/v1"
            disabled={readOnly(settings.base_url)}
            onChange={(e) => onChange({ ...form, base_url: e.target.value })}
          />
          <SourceNote id={`${id}-base-note`} view={settings.base_url} />
        </div>
      )}
      {PROVIDERS.map((p) => (
        <div className="field" key={p}>
          <label htmlFor={`${id}-key-${p}`}>
            {t('llm.key_label', { provider: PROVIDER_LABEL[p] })}
          </label>
          <input
            id={`${id}-key-${p}`}
            type="password"
            autoComplete="off"
            value={form.keys[p] ?? ''}
            placeholder={settings.api_keys[p].value ?? ''}
            disabled={readOnly(settings.api_keys[p])}
            aria-describedby={`${id}-key-${p}-note`}
            onChange={(e) => onChange({ ...form, keys: { ...form.keys, [p]: e.target.value } })}
          />
          <SourceNote id={`${id}-key-${p}-note`} view={settings.api_keys[p]} />
        </div>
      ))}
    </>
  );
}

/** Only what the user changed, never values set by CLI or env (UC12 AC3). */
export function llmPatch(settings: SettingsView, form: LlmForm) {
  const patch: Record<string, unknown> = {};
  const initial = llmForm(settings);
  for (const field of ['provider', 'model', 'base_url'] as const) {
    if (form[field] !== initial[field] && !readOnly(settings[field])) {
      patch[field] = form[field] || null;
    }
  }
  const keys = Object.fromEntries(
    Object.entries(form.keys).filter(
      ([p, value]) => value && !readOnly(settings.api_keys[p as Provider]),
    ),
  );
  if (Object.keys(keys).length) patch.api_keys = keys;
  return patch;
}
