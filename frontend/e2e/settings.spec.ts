import { expect, test } from '@playwright/test';

const KEY = 'sk-e2e-secret-key-123456';

test.afterAll(async ({ request }) => {
  await request.put('/api/settings', {
    headers: { 'X-Planner': '1' },
    data: { language: null, provider: null, model: null, api_keys: { anthropic: null } },
  });
});

test('language applies immediately after saving', async ({ page }) => {
  await page.goto('/settings');
  await page.getByLabel('Language').selectOption('it');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByRole('heading', { name: 'Impostazioni' })).toBeVisible();
  await page.getByLabel('Lingua').selectOption('');
  await page.getByRole('button', { name: 'Salva' }).click();
  await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible();
});

test('the projects folder set on the command line is read-only', async ({ page }) => {
  await page.goto('/settings');
  await expect(page.getByLabel('Projects folder')).toBeDisabled();
  await expect(page.getByText('Set by a command-line flag')).toBeVisible();
});

test('API keys are masked and the connection can be tested', async ({ page }) => {
  await page.goto('/settings');
  await page.getByLabel('Provider').selectOption('anthropic');
  await page.getByLabel('Model').fill('claude-test');
  await page.getByLabel('Anthropic API key').fill(KEY);
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByLabel('Anthropic API key')).toHaveAttribute('placeholder', 'sk-…456');
  await expect(page.getByLabel('Anthropic API key')).toHaveValue('');
  expect(await page.content()).not.toContain(KEY);
  await page.getByRole('button', { name: 'Test connection' }).click();
  await expect(page.getByText('Connection works.')).toBeVisible();
});

test.describe('Italian browser', () => {
  test.use({ locale: 'it-IT' });

  test('the UI follows the browser language when none is set', async ({ page }) => {
    await page.goto('/settings');
    await expect(page.getByRole('heading', { name: 'Impostazioni' })).toBeVisible();
    await expect(page.getByLabel('Lingua')).toHaveValue('');
  });
});
