import { expect, test, type Page } from '@playwright/test';

const node = (page: Page, title: string) =>
  page.locator('.react-flow__node-plan').filter({ has: page.getByText(title, { exact: true }) });

async function send(page: Page, text: string) {
  const box = page.getByLabel('Message');
  await box.fill(text);
  await box.press('Enter');
}

test('plan a project through the chat', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'New project' }).click();
  const chat = page.getByRole('complementary', { name: 'Chat' });
  await expect(chat.getByLabel('Message')).toBeFocused(); // UC3 AC1

  // a clarification: a question and no change
  await send(page, 'I want to run a 10 km race');
  await expect(chat.getByText('How many hours per week')).toBeVisible();
  await expect(page.getByText('No activities yet.')).toBeVisible();

  // the plan
  await send(page, '3 hours a week, I run 3 km today');
  await expect(chat.getByText('Here is a first plan.')).toBeVisible();
  await expect(chat.getByText('+5 added')).toBeVisible();
  await expect(node(page, 'Build endurance')).toBeVisible(); // never saved: no markers yet
  await expect(page.getByLabel('Project title')).toHaveValue('Run a 10 km race');

  // still invalid after the retries: an error, nothing changes
  await send(page, 'remove something');
  await expect(chat.getByRole('alert')).toContainText("could not be applied");
  await expect(node(page, 'Get running shoes')).toBeVisible();
  await expect(chat.getByText('remove something')).toBeVisible(); // the message stays

  // cancel while thinking: nothing changes
  await send(page, 'drop the shoes');
  await expect(chat.getByText('Thinking…')).toBeVisible();
  await chat.getByRole('button', { name: 'Cancel' }).click();
  await expect(chat.getByText('Thinking…')).toHaveCount(0);
  await page.waitForTimeout(6000); // longer than the scripted delay
  page.on('dialog', (dialog) => void dialog.accept()); // beforeunload
  await page.reload();
  await expect(node(page, 'Get running shoes')).toBeVisible();
  await expect(page.getByRole('complementary', { name: 'Chat' }).getByText('drop the shoes')).toBeVisible();

  // the assistant deletes the composite the user is inside: the view returns to the top level
  await page.getByRole('button', { name: 'Open Build endurance' }).click();
  await send(page, 'drop the endurance phase');
  await expect(page.getByText('Removed that phase.')).toBeVisible();
  await expect(page.getByRole('navigation', { name: 'Breadcrumb' })).not.toContainText('Build endurance');
  await expect(node(page, 'Race day')).toBeVisible();
});
