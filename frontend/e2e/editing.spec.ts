import { expect, test, type Page } from '@playwright/test';
import { savedProject } from './helpers';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });
const card = (page: Page) => page.getByRole('dialog', { name: 'Activity' });

async function rename(page: Page, title: string) {
  const field = card(page).getByLabel('Title');
  await field.fill(title);
  await field.blur();
  await expect(node(page, title)).toBeVisible();
}

async function connect(page: Page, from: string, to: string) {
  // a real, gradual drag: Firefox and WebKit need the intermediate pointer moves
  await node(page, from).hover();
  const source = await node(page, from).locator('.react-flow__handle.source').boundingBox();
  const target = await node(page, to).locator('.react-flow__handle.target').boundingBox();
  if (!source || !target) throw new Error('handles not found');
  await page.mouse.move(source.x + source.width / 2, source.y + source.height / 2);
  await page.mouse.down();
  await page.mouse.move(target.x + target.width / 2, target.y + target.height / 2, { steps: 12 });
  await page.mouse.up();
}

test('build a small plan by hand', async ({ page, request }) => {
  const id = await savedProject(request, 'By hand');
  await page.goto(`/projects/${id}`);

  await page.getByRole('button', { name: 'Add an activity' }).click();
  await rename(page, 'Alpha');
  await card(page).getByRole('button', { name: 'Close' }).click();
  await page.getByRole('button', { name: 'Add activity' }).click();
  await rename(page, 'Beta');
  await card(page).getByRole('button', { name: 'Close' }).click();

  await connect(page, 'Alpha', 'Beta');
  await expect(page.locator('.react-flow__edge:not(.is-terminus)')).toHaveCount(1);
  await expect(node(page, 'Beta')).toContainText('Waiting');

  await connect(page, 'Beta', 'Alpha');
  await expect(page.getByRole('alert')).toContainText('loop');
  await expect(page.locator('.react-flow__edge:not(.is-terminus)')).toHaveCount(1);

  // card fields
  await node(page, 'Alpha').click();
  await expect(card(page).getByText('Not verifiable yet')).toBeVisible();
  await card(page).getByLabel('Done when').fill('Plan written down');
  await card(page).getByLabel('Done when').blur();
  await card(page).getByRole('radio', { name: 'High' }).check();
  await expect(node(page, 'Alpha')).toContainText('High');
  await expect(node(page, 'Alpha')).not.toContainText('Not verifiable yet');

  // ticking a waiting activity is allowed, with a notice
  await card(page).getByRole('button', { name: 'Close' }).click(); // the open card covers the canvas edge
  await node(page, 'Beta').click();
  await card(page).getByRole('checkbox', { name: 'Completed' }).check();
  await expect(card(page).getByRole('status')).toContainText('still waiting');
  await expect(node(page, 'Beta')).toContainText('Completed');
  await card(page).getByRole('checkbox', { name: 'Completed' }).uncheck();

  // split: Beta becomes a composite with one child, and the view zooms in
  await card(page).getByRole('button', { name: 'Split into sub-activities' }).click();
  await expect(page.getByRole('navigation', { name: 'Breadcrumb' })).toContainText('Beta');
  await expect(node(page, 'New activity')).toBeVisible();
  await page.keyboard.press('Escape'); // closes the card
  await page.keyboard.press('Escape'); // zooms out
  await expect(node(page, 'Beta')).toContainText('0/1');
  // focus follows the level once the transition ends (MWG focus routing)
  await expect(page.getByRole('navigation', { name: 'Breadcrumb' }).locator('[aria-current=page]')).toBeFocused();

  // deleting a composite asks for confirmation
  await node(page, 'Beta').focus();
  await page.keyboard.press('Delete');
  const confirm = page.getByRole('dialog', { name: 'Delete this composite?' });
  await expect(confirm).toBeVisible();
  await confirm.getByRole('button', { name: 'Delete' }).click();
  await expect(node(page, 'Beta')).toHaveCount(0);
  await expect(page.locator('.react-flow__edge:not(.is-terminus)')).toHaveCount(0);
});

test('move an activity into a phase', async ({ page, request }) => {
  const id = await savedProject(request, 'Move', [
    { op: 'add_node', node: { id: 'n1', title: 'Phase' } },
    { op: 'add_node', node: { id: 'n2', parent_id: 'n1', title: 'Inside' } },
    { op: 'add_node', node: { id: 'n3', title: 'Loose' } },
  ]);
  await page.goto(`/projects/${id}`);
  await node(page, 'Loose').click();
  await card(page).getByRole('button', { name: 'Move to…' }).click();
  await page.getByRole('button', { name: 'Phase', exact: true }).click();
  await expect(node(page, 'Loose')).toHaveCount(0);
  await expect(node(page, 'Phase')).toContainText('0/2');
});
