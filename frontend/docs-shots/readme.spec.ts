import { expect, test, type Page } from '@playwright/test';
import { savedProject } from '../e2e/helpers';

const OUT = '../docs/assets/screenshots';
const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });

async function say(page: Page, text: string) {
  await page.getByLabel('Message').fill(text);
  await page.getByLabel('Message').press('Enter');
}

async function tick(page: Page, title: string) {
  await node(page, title).click();
  await page.getByRole('dialog', { name: 'Activity' }).getByRole('checkbox', { name: 'Completed' }).check();
  await page.getByRole('dialog', { name: 'Activity' }).getByRole('button', { name: 'Close' }).click();
}

const settle = (page: Page) => page.mouse.move(4, 896).then(() => page.waitForTimeout(500));

test('README screenshots', async ({ page, request }) => {
  // two more projects for the home screen
  await savedProject(request, 'Read 12 books this year', [
    { op: 'update_project', changes: { goal: 'One book a month, finished and noted.' } },
    ...Array.from({ length: 12 }, (_, i) => ({
      op: 'add_node',
      node: { id: `n${i + 1}`, title: `Book ${i + 1}`, done_when: 'Finished, one page of notes', depends_on: i ? [`n${i}`] : [] },
    })),
    ...[1, 2, 3, 4].map((i) => ({ op: 'set_completed', id: `n${i}`, completed: true })),
  ]);
  await savedProject(request, 'Change to a product role', [
    { op: 'update_project', changes: { goal: 'Move from support to a junior product manager role within a year.' } },
    { op: 'add_node', node: { id: 'n1', title: 'Talk to three product managers', done_when: 'Three conversations noted' } },
    { op: 'add_node', node: { id: 'n2', title: 'Finish a product course', done_when: 'Certificate received', depends_on: ['n1'] } },
    { op: 'add_node', node: { id: 'n3', title: 'Ship one internal improvement', done_when: 'Change live and measured', depends_on: ['n2'] } },
    { op: 'add_node', node: { id: 'n4', title: 'Apply to five roles', done_when: 'Five applications sent', depends_on: ['n3'] } },
    { op: 'set_completed', id: 'n1', completed: true },
  ]);

  // the main project, planned through the chat
  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto('/');
  await page.getByRole('button', { name: 'New project' }).click();
  await say(page, 'I want to run a 10 km race.');
  await expect(page.getByText('Two questions before I plan')).toBeVisible();
  await say(page, 'I can run 3 km today. About 3 hours a week, and I would like to race in April.');
  await expect(node(page, 'Race day')).toBeVisible();
  await page.keyboard.press('Control+s');
  await expect(page.getByText('Unsaved changes', { exact: true })).toHaveCount(0);
  await tick(page, 'Get running shoes fitted');
  await settle(page);
  await page.screenshot({ path: `${OUT}/project-light.png` });

  await node(page, 'Strength and mobility').click();
  await settle(page);
  await page.screenshot({ path: `${OUT}/card-light.png` });
  await page.keyboard.press('Escape');

  await page.getByRole('button', { name: 'Open Build a running base' }).click();
  await tick(page, 'Run 3 times a week');
  await settle(page);
  await page.screenshot({ path: `${OUT}/inner-light.png` });
  await page.keyboard.press('Control+s');
  await expect(page.getByText('Unsaved changes', { exact: true })).toHaveCount(0);

  const id = page.url().split('/').pop() as string;
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto(`/projects/${id}`);
  await settle(page);
  await page.screenshot({ path: `${OUT}/project-dark.png` });

  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto('/');
  await expect(page.getByRole('listitem').filter({ hasText: 'Run a 10 km race' })).toBeVisible();
  await settle(page);
  await page.screenshot({ path: `${OUT}/home-light.png` });
  await page.emulateMedia({ colorScheme: 'dark' });
  await settle(page);
  await page.screenshot({ path: `${OUT}/home-dark.png` });
});
