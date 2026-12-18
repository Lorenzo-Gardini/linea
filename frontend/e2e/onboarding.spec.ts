import { expect, test } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

test('first launch asks for the projects folder and offers to create it', async ({ page }) => {
  const folder = join(mkdtempSync(join(tmpdir(), 'planner-onb-')), 'My plans');
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Welcome to Planner' })).toBeVisible();
  const field = page.getByLabel('Projects folder');
  await expect(field).toHaveValue('~/Documents/Planner');
  await field.fill(folder);
  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByText('This folder does not exist yet.')).toBeVisible();
  await page.getByRole('button', { name: 'Create folder' }).click();
  await page.getByRole('button', { name: 'Continue' }).click();
  await expect(page.getByRole('heading', { name: 'Connect an assistant' })).toBeVisible();
  await page.getByRole('button', { name: 'Skip' }).click();
  await expect(page.getByRole('heading', { name: 'Projects' })).toBeVisible();
});
