// Regressions from the phase 5 final review.
import { expect, test, type Page } from '@playwright/test';
import { savedProject } from './helpers';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });
const card = (page: Page) => page.getByRole('dialog', { name: 'Activity' });
const TWO = [
  { op: 'add_node', node: { id: 'n1', title: 'Alpha', done_when: 'a' } },
  { op: 'add_node', node: { id: 'n2', title: 'Beta', done_when: 'b' } },
];

test('rapid edits build on each other', async ({ page, request }) => {
  const id = await savedProject(request, 'Rapid', TWO);
  await page.goto(`/projects/${id}`);
  await node(page, 'Alpha').focus();
  await page.keyboard.press('Space');
  await page.keyboard.press('Space');
  await expect(node(page, 'Alpha')).toContainText('Ready');
  await page.getByRole('button', { name: 'Add activity' }).dblclick();
  await expect(node(page, 'New activity')).toHaveCount(2);
  await expect(page.getByRole('alert')).toHaveCount(0);
});

test('typing in the card is kept on Esc and included in Ctrl+S', async ({ page, request }) => {
  const id = await savedProject(request, 'Typing', TWO);
  await page.goto(`/projects/${id}`);
  await node(page, 'Alpha').click();
  await card(page).getByLabel('Description').fill('kept on Esc');
  await page.keyboard.press('Escape');
  await node(page, 'Beta').click();
  await card(page).getByLabel('Description').fill('saved with Ctrl+S');
  await page.keyboard.press('Control+s');
  await expect(page.getByText('Unsaved changes', { exact: true })).toHaveCount(0);
  const saved = await (await request.get(`/api/projects/${id}`)).json();
  const description = (nodeId: string) =>
    saved.project.nodes.find((n: { id: string }) => n.id === nodeId).description;
  expect(description('n1')).toBe('kept on Esc');
  expect(description('n2')).toBe('saved with Ctrl+S');
});

test('the browser Back button asks before leaving unsaved changes', async ({ page, request }) => {
  const title = `Back ${Date.now()}`;
  const id = await savedProject(request, title, TWO);
  await page.goto('/');
  await page.getByRole('link', { name: title }).click(); // in-app navigation, then Back = popstate
  await expect(page).toHaveURL(new RegExp(id));
  await page.getByRole('button', { name: 'Add activity' }).click();
  await card(page).getByRole('button', { name: 'Close' }).click();
  await page.goBack();
  const dialog = page.getByRole('dialog', { name: 'Leave with unsaved changes?' });
  await expect(dialog).toBeVisible();
  await expect(page).toHaveURL(new RegExp(id));
  await dialog.getByRole('button', { name: 'Stay' }).click();
  await expect(node(page, 'New activity')).toBeVisible();
});

test('a dependency can be added and removed from the card (keyboard)', async ({ page, request }) => {
  const id = await savedProject(request, 'Deps', TWO);
  await page.goto(`/projects/${id}`);
  await node(page, 'Beta').focus();
  await page.keyboard.press('Enter');
  await card(page).getByRole('button', { name: 'Depends on…' }).click();
  await page.getByRole('checkbox', { name: 'Alpha' }).check();
  await expect(page.locator('.react-flow__edge:not(.is-terminus)')).toHaveCount(1);
  await expect(node(page, 'Beta')).toContainText('Waiting');
  await page.getByRole('checkbox', { name: 'Alpha' }).uncheck();
  await expect(page.locator('.react-flow__edge:not(.is-terminus)')).toHaveCount(0);
});

test('an open card leaves the header and the chat usable', async ({ page, request }) => {
  const id = await savedProject(request, 'Overlay', TWO);
  await page.goto(`/projects/${id}`);
  await page.getByRole('button', { name: 'Add activity' }).click();
  await expect(card(page)).toBeVisible();
  await page.getByRole('button', { name: 'Discard' }).click({ timeout: 2000 });
  await expect(page.getByRole('dialog', { name: 'Discard unsaved changes?' })).toBeVisible();
  await page.keyboard.press('Escape');
  await page.getByLabel('Message').click({ timeout: 2000 });
});
