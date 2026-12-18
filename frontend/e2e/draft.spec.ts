import { expect, test, type Page } from '@playwright/test';
import { readFileSync, writeFileSync } from 'node:fs';
import { projectFile, savedProject, TRAINING_PLAN } from './helpers';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan, .react-flow__node-ghost').filter({ has: page.getByText(title, { exact: true }) });
const unsaved = (page: Page) => page.getByText('Unsaved changes', { exact: true });

async function addActivity(page: Page) {
  await page.getByRole('button', { name: 'Add activity' }).click();
  await page.getByRole('dialog', { name: 'Activity' }).getByRole('button', { name: 'Close' }).click();
  await expect(unsaved(page)).toBeVisible();
}

test('markers and the unsaved indicator clear on Ctrl+S', async ({ page, request }) => {
  const id = await savedProject(request, 'Markers', [
    { op: 'add_node', node: { id: 'n1', title: 'Keep' } },
    { op: 'add_node', node: { id: 'n2', title: 'Remove me' } },
  ]);
  await page.goto(`/projects/${id}`);
  await expect(unsaved(page)).toHaveCount(0);
  await addActivity(page);
  await expect(node(page, 'New activity')).toContainText('Added');
  await node(page, 'Remove me').focus();
  await page.keyboard.press('Delete');
  await expect(node(page, 'Remove me')).toContainText('Deleted');
  await page.keyboard.press('Control+s');
  await expect(unsaved(page)).toHaveCount(0);
  await expect(node(page, 'New activity')).not.toContainText('Added');
  await expect(node(page, 'Remove me')).toHaveCount(0);
});

test('the draft survives a page reload', async ({ page, request }) => {
  const id = await savedProject(request, 'Reload', [{ op: 'add_node', node: { id: 'n1', title: 'A' } }]);
  await page.goto(`/projects/${id}`);
  await addActivity(page);
  page.on('dialog', (dialog) => void dialog.accept()); // beforeunload
  await page.reload();
  await expect(node(page, 'New activity')).toContainText('Added');
  await expect(unsaved(page)).toBeVisible();
});

test('discard reverts the plan after confirmation', async ({ page, request }) => {
  const id = await savedProject(request, 'Discard', [{ op: 'add_node', node: { id: 'n1', title: 'A' } }]);
  await page.goto(`/projects/${id}`);
  await addActivity(page);
  await page.getByRole('button', { name: 'Discard' }).click();
  await page.getByRole('dialog', { name: 'Discard unsaved changes?' }).getByRole('button', { name: 'Discard' }).click();
  await expect(node(page, 'New activity')).toHaveCount(0);
  await expect(unsaved(page)).toHaveCount(0);
});

test('discarding a never-saved project returns home', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'New project' }).click();
  await expect(unsaved(page)).toBeVisible();
  await page.getByRole('button', { name: 'Discard' }).click();
  await page.getByRole('dialog', { name: 'Discard unsaved changes?' }).getByRole('button', { name: 'Discard' }).click();
  await expect(page).toHaveURL(/\/$/);
});

test('a conflict offers to overwrite the file', async ({ page, request }) => {
  const id = await savedProject(request, 'Conflict', [{ op: 'add_node', node: { id: 'n1', title: 'A' } }]);
  await page.goto(`/projects/${id}`);
  await addActivity(page);
  const file = await projectFile(request, id);
  const data = JSON.parse(readFileSync(file, 'utf-8'));
  writeFileSync(file, JSON.stringify({ ...data, revision: data.revision + 5 }, null, 2));
  await page.getByRole('button', { name: 'Save' }).click();
  const dialog = page.getByRole('dialog', { name: 'This project changed on disk' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('button', { name: 'Overwrite' }).click();
  await expect(unsaved(page)).toHaveCount(0);
  expect(JSON.parse(readFileSync(file, 'utf-8')).revision).toBe(data.revision + 6);
});

test('leaving with unsaved changes asks first', async ({ page, request }) => {
  const title = `Leave ${Date.now()}`;
  const id = await savedProject(request, title, [{ op: 'add_node', node: { id: 'n1', title: 'A' } }]);
  await page.goto(`/projects/${id}`);
  await addActivity(page);
  await page.getByRole('link', { name: 'Home' }).click();
  const dialog = page.getByRole('dialog', { name: 'Leave with unsaved changes?' });
  await dialog.getByRole('button', { name: 'Stay' }).click();
  await expect(page).toHaveURL(new RegExp(id));
  await page.getByRole('link', { name: 'Home' }).click();
  await dialog.getByRole('button', { name: 'Save and leave' }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('listitem').filter({ hasText: title })).toContainText('0/2');
});

test('title, goal and context can be edited by hand', async ({ page, request }) => {
  const id = await savedProject(request, 'Untitled', TRAINING_PLAN);
  await page.goto(`/projects/${id}`);
  const title = page.getByLabel('Project title');
  await title.fill('Run a 10 km race');
  await title.blur();
  await expect(unsaved(page)).toBeVisible();
  await page.getByRole('button', { name: 'Goal and context' }).click();
  const details = page.getByRole('dialog', { name: 'Goal and context' });
  await details.getByLabel('Goal').fill('Finish a 10 km race');
  await details.getByLabel('Goal').blur();
  await details.getByRole('button', { name: 'Close' }).click();
  await page.getByRole('button', { name: 'Details of Training' }).click();
  await expect(page.getByRole('dialog', { name: 'Composite' })).toBeVisible();
  await page.keyboard.press('Control+s');
  await expect(unsaved(page)).toHaveCount(0);
  const saved = await (await request.get(`/api/projects/${id}`)).json();
  expect(saved.project.title).toBe('Run a 10 km race');
  expect(saved.project.goal).toBe('Finish a 10 km race');
});
