// Frontend open points from phase 5.
import { expect, test, type Page } from '@playwright/test';
import { savedProject } from './helpers';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });
const card = (page: Page) => page.getByRole('dialog', { name: 'Activity' });

test('the card takes focus on open and gives it back to its station on close', async ({ page, request }) => {
  const id = await savedProject(request, `Focus ${Date.now()}`, [
    { op: 'add_node', node: { id: 'n1', title: 'Alpha', done_when: 'a' } },
  ]);
  await page.goto(`/projects/${id}`);
  await node(page, 'Alpha').focus();
  await page.keyboard.press('Enter');
  await expect(card(page).getByLabel('Title')).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(card(page)).toHaveCount(0);
  await expect(node(page, 'Alpha')).toBeFocused();
});

test('an emptied title in the card goes back to the saved one', async ({ page, request }) => {
  const id = await savedProject(request, `Title ${Date.now()}`, [
    { op: 'add_node', node: { id: 'n1', title: 'Alpha', done_when: 'a' } },
  ]);
  await page.goto(`/projects/${id}`);
  await node(page, 'Alpha').click();
  const title = card(page).getByLabel('Title');
  await title.fill('');
  await title.blur();
  await expect(title).toHaveValue('Alpha');
});

test('a failure loading the settings is shown and can be retried', async ({ page }) => {
  await page.route('**/api/settings', (route) => route.abort());
  await page.goto('/');
  await expect(page.getByRole('alert')).toContainText('could not start');
  await page.unroute('**/api/settings');
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.getByRole('heading', { name: 'Projects' })).toBeVisible();
});

test('a malformed project address shows the not-found page', async ({ page }) => {
  await page.goto('/projects/%E0');
  await expect(page.getByText('Page not found.')).toBeVisible();
});
