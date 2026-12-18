// The four end-to-end flows of docs/wiki/08-testing-strategy.md, in one session.
import { expect, test, type Page } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });
const card = (page: Page) => page.getByRole('dialog', { name: 'Activity' });
const header = (page: Page) => page.locator('header.project-header');

async function tick(page: Page, title: string) {
  await node(page, title).click();
  await card(page).getByRole('checkbox', { name: 'Completed' }).check();
  await expect(node(page, title)).toContainText('Completed');
  await card(page).getByRole('button', { name: 'Close' }).click();
}

test('onboarding, chat plan, zoom, ticks, save, reload, discard', async ({ page }) => {
  // (1) onboarding, then a project created through the chat
  await page.goto('/');
  await page.getByLabel('Projects folder').fill(join(mkdtempSync(join(tmpdir(), 'planner-flows-')), 'plans'));
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByRole('button', { name: 'Create folder' }).click();
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByRole('button', { name: 'Skip' }).click();
  await page.getByRole('button', { name: 'New project' }).click();
  const box = page.getByLabel('Message');
  await box.fill('I want to run a 10 km race. 3 hours a week, I run 3 km today.');
  await box.press('Enter');
  await expect(page.getByLabel('Project title')).toHaveValue('Run a 10 km race');
  await expect(node(page, 'Build endurance')).toContainText('0/2 · 0 %');

  // (2) zoom into the composite and back
  await page.getByRole('button', { name: 'Open Build endurance' }).click();
  await expect(node(page, 'Run 5 km')).toBeVisible();

  // (3) ticks: the composite turns complete and progress updates everywhere
  await tick(page, 'Run 5 km');
  await tick(page, 'Run 8 km');
  await page.keyboard.press('Escape');
  await expect(node(page, 'Build endurance')).toContainText('2/2 · 100 %');
  await expect(node(page, 'Build endurance').locator('.plan-node')).toHaveClass(/is-completed/);
  await expect(header(page)).toContainText('2/4');

  // (4) save, reload, state persists; discard reverts
  await page.keyboard.press('Control+s');
  await expect(page.getByText('Unsaved changes', { exact: true })).toHaveCount(0);
  await page.reload();
  await expect(header(page)).toContainText('2/4');
  await tick(page, 'Get running shoes');
  await expect(header(page)).toContainText('3/4');
  await page.getByRole('button', { name: 'Discard' }).click();
  await page.getByRole('dialog', { name: 'Discard unsaved changes?' }).getByRole('button', { name: 'Discard' }).click();
  await expect(header(page)).toContainText('2/4');
  await expect(node(page, 'Get running shoes')).toContainText('Ready');
});
