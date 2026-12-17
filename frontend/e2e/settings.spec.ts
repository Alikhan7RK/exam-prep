import { expect, test } from '@playwright/test';

import { PASSWORD, formReady, register } from './helpers';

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

test('change the password and log in with the new one', async ({ page }) => {
  const username = await register(page);
  await page.getByRole('link', { name: 'Settings' }).click();
  await formReady(page.getByLabel('Current password'));

  await page.getByLabel('Current password').fill('wrong-password');
  await page.getByLabel('New password', { exact: true }).fill('Brand-New-Pass-99');
  await page.getByLabel('Repeat new password').fill('Brand-New-Pass-99');
  await page.getByRole('button', { name: 'Change password' }).click();
  await expect(page.getByRole('alert')).toContainText('current password is not correct');

  await page.getByLabel('Current password').fill(PASSWORD);
  await page.getByLabel('Repeat new password').fill('Something-Else-1');
  await page.getByRole('button', { name: 'Change password' }).click();
  await expect(page.getByRole('alert')).toContainText('do not match');

  await page.getByLabel('Repeat new password').fill('Brand-New-Pass-99');
  await page.getByRole('button', { name: 'Change password' }).click();
  await expect(page.getByText('Password changed ✓')).toBeVisible();
  await expect(page.getByLabel('Current password')).toHaveValue('');

  await page.getByRole('button', { name: 'Log out' }).click();
  await formReady(page.getByLabel('Username'));
  await page.getByLabel('Username').fill(username);
  await page.getByLabel('Password').fill('Brand-New-Pass-99');
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Your decks' })).toBeVisible();
});
