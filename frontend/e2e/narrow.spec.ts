// Narrow windows and the line's finishing touches (open points from phase 6).
import { expect, test, type Page } from '@playwright/test';
import { savedProject, TRAINING_PLAN } from './helpers';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });

async function goalProject(request: Parameters<typeof savedProject>[0]) {
  return savedProject(request, `Line ${Date.now()}`, [
    { op: 'update_project', changes: { goal: 'Finish a 10 km race in April' } },
    ...TRAINING_PLAN,
  ]);
}

test.describe('at 800 px', () => {
  test.use({ viewport: { width: 800, height: 900 } });

  test('the chat starts closed and every header action stays on screen', async ({ page, request }) => {
    const id = await goalProject(request);
    await page.goto(`/projects/${id}`);
    await expect(page.getByLabel('Message')).toBeHidden();
    for (const name of ['Goal and context', 'Discard', 'Save']) {
      const box = await page.getByRole('button', { name, exact: true }).boundingBox();
      expect(box && box.x + box.width).toBeLessThanOrEqual(800);
    }
    await page.getByRole('button', { name: 'Show chat' }).click();
    await expect(page.getByLabel('Message')).toBeVisible();
  });
});

test.describe('at 390 px', () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test('the node card takes the whole width', async ({ page, request }) => {
    const id = await goalProject(request);
    await page.goto(`/projects/${id}`);
    await node(page, 'Get ready').click();
    const box = await page.getByRole('dialog', { name: 'Activity' }).boundingBox();
    expect(box?.width).toBeGreaterThanOrEqual(380);
    await page.getByRole('dialog', { name: 'Activity' }).getByRole('button', { name: 'Close' }).click();
    await expect(node(page, 'Get ready')).toBeVisible();
  });
});

test('the goal is the terminus of the top-level line', async ({ page, request }) => {
  const id = await goalProject(request);
  await page.goto(`/projects/${id}`);
  await expect(page.locator('.terminus')).toContainText('Finish a 10 km race in April');
  await page.getByRole('button', { name: 'Open Training' }).click();
  await expect(page.locator('.terminus')).toHaveCount(0);
});

test('completing a step marks the moment on its station and on the next stop', async ({ page, request }) => {
  const id = await goalProject(request);
  await page.goto(`/projects/${id}`);
  await node(page, 'Get ready').focus();
  await page.keyboard.press('Space');
  await expect(node(page, 'Get ready').locator('.station')).toHaveClass(/moment-filled/);
  await expect(node(page, 'Training').locator('.station')).toHaveClass(/moment-arrived/);
});

test('the terminus never lands on a deleted station', async ({ page, request }) => {
  const id = await goalProject(request);
  await page.goto(`/projects/${id}`);
  await node(page, 'Race').focus();
  await page.keyboard.press('Delete');
  const ghost = await page.locator('.react-flow__node-ghost').boundingBox();
  const terminus = await page.locator('.react-flow__node-terminus').boundingBox();
  if (!ghost || !terminus) throw new Error('ghost or terminus missing');
  const overlap = !(
    terminus.x >= ghost.x + ghost.width ||
    ghost.x >= terminus.x + terminus.width ||
    terminus.y >= ghost.y + ghost.height ||
    ghost.y >= terminus.y + terminus.height
  );
  expect(overlap).toBe(false);
});
