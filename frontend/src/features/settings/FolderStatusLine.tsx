import { useT } from '../../i18n/i18n';
import type { FolderStatus } from './useFolderCheck';

export function FolderStatusLine(props: {
  id: string;
  status: FolderStatus;
  message: string;
  onCreate: () => void;
}) {
  const t = useT();
  const { id, status, message, onCreate } = props;
  return (
    <p id={id} className="field-note" role="status">
      {status === 'missing' && (
        <>
          {t('folder.missing')}{' '}
          <button type="button" onClick={onCreate}>
            {t('folder.create')}
          </button>
        </>
      )}
      {status === 'not_writable' && <span className="danger">{t('folder.not_writable')}</span>}
      {status === 'invalid' && <span className="danger">{message || t('folder.invalid')}</span>}
      {status === 'ready' && t('folder.ready')}
    </p>
  );
}
