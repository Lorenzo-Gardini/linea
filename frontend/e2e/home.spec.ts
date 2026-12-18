import { expect, test } from '@playwright/test';
import { savedProject } from './helpers';

test('"New project" is the first card and opens a new project', async ({ page }) => {
  await page.goto('/');
  const cards = page.getByRole('listitem');
  await expect(cards.first()).toContainText('New project');
  await cards.first().getByRole('button', { name: 'New project' }).click();
  await expect(page).toHaveURL(/\/projects\/[0-9a-f-]+$/);
});

test('a saved project shows its progress and can be deleted after confirmation', async ({
  page,
  request,
}) => {
  const title = `Run 10 km ${Date.now()}`;
  await savedProject(request, title, [
    { op: 'update_project', changes: { goal: 'Finish a 10 km race without walking' } },
    { op: 'add_node', node: { id: 'n1', title: 'Buy shoes' } },
    { op: 'set_completed', id: 'n1', completed: true },
    { op: 'add_node', node: { id: 'n2', title: 'First run' } },
  ]);
  await page.goto('/');
  const card = page.getByRole('listitem').filter({ hasText: title });
  await expect(card).toContainText('Finish a 10 km race');
  await expect(card).toContainText('1/2');
  await expect(card).toContainText('1 ready');
  await expect(card).toContainText('Next stop: First run');
  await expect(card.getByRole('progressbar')).toHaveAttribute('aria-valuenow', /\d+/);
  await expect(card).toContainText('now');

  await card.getByRole('button', { name: `Actions for ${title}` }).click();
  await page.getByRole('button', { name: 'Delete' }).click();
  const dialog = page.getByRole('dialog', { name: 'Delete this project?' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'Cancel' }).click();
  await expect(card).toBeVisible();

  await card.getByRole('button', { name: `Actions for ${title}` }).click();
  await page.getByRole('button', { name: 'Delete' }).click();
  await dialog.getByRole('button', { name: 'Delete' }).click();
  await expect(card).toHaveCount(0);
});

test('newest project comes first', async ({ page, request }) => {
  const older = `Older ${Date.now()}`;
  const newer = `Newer ${Date.now()}`;
  await savedProject(request, older);
  await savedProject(request, newer);
  await page.goto('/');
  await expect(page.getByRole('listitem').filter({ hasText: older })).toBeVisible();
  const titles = await page.getByRole('listitem').allInnerTexts();
  expect(titles.findIndex((t) => t.includes(newer))).toBeLessThan(
    titles.findIndex((t) => t.includes(older)),
  );
});

test('the home loads the project list once', async ({ page }) => {
  let calls = 0;
  page.on('request', (r) => r.url().endsWith('/api/projects') && r.method() === 'GET' && calls++);
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'New project' })).toBeVisible();
  await page.waitForTimeout(1000);
  expect(calls).toBe(1);
});
