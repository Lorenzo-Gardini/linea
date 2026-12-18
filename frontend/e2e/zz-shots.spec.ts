import { test } from '@playwright/test';
import { savedProject, TRAINING_PLAN } from './helpers';
const OUT = '../.impeccable/review';
for (const scheme of ['light', 'dark'] as const) {
  test(`shots ${scheme}`, async ({ page, request }) => {
    await page.emulateMedia({ colorScheme: scheme });
    await page.setViewportSize({ width: 1440, height: 900 });
    const id = await savedProject(request, 'Run a 10 km race', [
      { op: 'update_project', changes: { goal: 'Finish a 10 km race without walking, in the spring.' } },
      ...TRAINING_PLAN,
      { op: 'add_node', node: { id: 'n6', title: 'Buy a sports watch', effort: 'low', done_when: 'Watch on the wrist', depends_on: ['n1'] } },
      { op: 'set_completed', id: 'n1', completed: true },
      { op: 'set_completed', id: 'n3', completed: true },
    ]);
    await page.goto('/');
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${OUT}/home-${scheme}.png` });
    await page.goto(`/projects/${id}`);
    await page.waitForTimeout(600);
    await page.screenshot({ path: `${OUT}/project-${scheme}.png` });
    await page.locator('.react-flow__node', { hasText: 'Buy a sports watch' }).click();
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${OUT}/card-${scheme}.png` });
    await page.keyboard.press('Escape');
    await page.getByRole('button', { name: 'Open Training' }).click();
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${OUT}/inner-${scheme}.png` });
    await page.goto('/settings');
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT}/settings-${scheme}.png`, fullPage: true });
  });
}
