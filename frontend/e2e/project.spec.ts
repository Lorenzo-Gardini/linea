import { expect, test, type Page } from '@playwright/test';
import { savedProject, TRAINING_PLAN } from './helpers';

const node = (page: Page, title: string) => page.locator('.react-flow__node-plan', { hasText: title });

test('the top level shows phases, statuses, effort and progress', async ({ page, request }) => {
  const id = await savedProject(request, 'Run a 10 km race', TRAINING_PLAN);
  await page.goto(`/projects/${id}`);
  await expect(page.getByRole('heading', { name: 'Run a 10 km race' })).toBeVisible();
  await expect(page.locator('header').getByText('0/4 · 0 %')).toBeVisible();
  await expect(node(page, 'Get ready')).toContainText('Ready');
  await expect(node(page, 'Get ready')).toContainText('Medium');
  await expect(node(page, 'Race')).toContainText('Waiting');
  await expect(node(page, 'Race')).toContainText('High');
  await expect(node(page, 'Race')).toContainText('Not verifiable yet');
  await expect(node(page, 'Training')).toContainText('0/2 · 0 %');
  await expect(node(page, 'Run 3 km')).toHaveCount(0);
});

test('a composite zooms in and back out', async ({ page, request }) => {
  const id = await savedProject(request, 'Zoom test', TRAINING_PLAN);
  await page.goto(`/projects/${id}`);
  await page.getByRole('button', { name: 'Open Training' }).click();
  await expect(node(page, 'Run 3 km')).toBeVisible();
  await expect(node(page, 'Get ready')).toHaveCount(0);
  const crumbs = page.getByRole('navigation', { name: 'Breadcrumb' });
  await expect(crumbs.getByText('Training')).toHaveAttribute('aria-current', 'page');
  await page.keyboard.press('Escape');
  await expect(node(page, 'Get ready')).toBeVisible();

  await page.getByRole('button', { name: 'Open Training' }).click();
  await crumbs.getByRole('button', { name: 'Zoom test' }).click();
  await expect(node(page, 'Race')).toBeVisible();
});

test('an empty project says it has no activities yet', async ({ page, request }) => {
  const id = await savedProject(request, 'Empty');
  await page.goto(`/projects/${id}`);
  await expect(page.getByText('No activities yet.')).toBeVisible();
});
