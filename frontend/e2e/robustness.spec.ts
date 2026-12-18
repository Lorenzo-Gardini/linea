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

test('the canvas refits when activities are added', async ({ page, request }) => {
  const id = await savedProject(request, `Fit ${Date.now()}`, [
    { op: 'add_node', node: { id: 'n1', title: 'First', done_when: 'a' } },
  ]);
  await page.goto(`/projects/${id}`);
  for (let i = 0; i < 7; i++) {
    await page.getByRole('button', { name: 'Add activity' }).click();
    await page.keyboard.press('Escape');
  }
  await expect(page.locator('.react-flow__node-plan')).toHaveCount(8);
  await page.waitForTimeout(500);
  const canvas = await page.getByRole('region', { name: 'Plan' }).boundingBox();
  if (!canvas) throw new Error('no canvas');
  for (const box of await page.locator('.react-flow__node-plan').evaluateAll((els) =>
    els.map((e) => e.getBoundingClientRect().toJSON() as DOMRect),
  )) {
    expect(box.top).toBeGreaterThanOrEqual(canvas.y - 1);
    expect(box.bottom).toBeLessThanOrEqual(canvas.y + canvas.height + 1);
  }
});
