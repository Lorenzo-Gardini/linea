import { describe, expect, it } from 'vitest';
import en from '../i18n/en.json';
import it_ from '../i18n/it.json';

// every code the API can return (domain ErrorCode + docs/wiki/05 § errors + client-side)
const CODES = [
  'invalid_value', 'duplicate_id', 'id_sequence', 'unknown_node', 'depth_exceeded', 'not_sibling',
  'self_dependency', 'duplicate_dependency', 'dependency_absent', 'cycle', 'composite_completed',
  'not_activity', 'forbidden_origin', 'invalid_request', 'unreadable', 'invalid_folder', 'not_found',
  'revision_conflict', 'no_projects_dir', 'forbidden', 'settings_error', 'llm_not_configured',
  'llm_invalid', 'llm_error', 'network', 'folder_changed',
];

describe('error translations', () => {
  it.each(CODES)('%s is translated in every language', (code) => {
    expect(en).toHaveProperty(`error.${code}`);
    expect((it_ as Record<string, string>)[`error.${code}`]).toBeTruthy();
  });
});
