import { expect, test } from '@playwright/test';

import { formReady, register } from './helpers';

test('change the daily goal on the settings page', async ({ page }) => {
  await register(page);
  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(page.getByText("Today's goal: 0 / 20 cards")).toBeVisible();

  await page.getByRole('link', { name: 'Change goal' }).click();
  await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible();
  const goal = page.getByLabel('Cards per day');
  await expect(goal).toHaveValue('20');

  await goal.fill('0');
  await page.getByRole('button', { name: 'Save goal' }).click();
  await expect(page.getByRole('alert')).toContainText('from 1 to 500');

  await goal.fill('5');
  await page.getByRole('button', { name: 'Save goal' }).click();
  await expect(page.getByText('Saved ✓')).toBeVisible();

  await page.reload();
  await formReady(page.getByLabel('Cards per day'));
  await expect(page.getByLabel('Cards per day')).toHaveValue('5');
  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(page.getByText("Today's goal: 0 / 5 cards")).toBeVisible();
});
