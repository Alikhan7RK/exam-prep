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

test.describe('time zone', () => {
  test.use({ timezoneId: 'Asia/Tokyo' });

  test('defaults to the browser time zone and can be changed', async ({ page }) => {
    // Signing up sends the browser's time zone along with the new account.
    await register(page);
    await page.getByRole('link', { name: 'Settings' }).click();
    const zone = page.getByRole('combobox', { name: 'Time zone' });
    await formReady(zone);
    await expect(zone).toHaveValue('Asia/Tokyo');
    await expect(page.getByText('Your browser is set to')).toBeHidden();

    await zone.selectOption('Asia/Qyzylorda');
    await expect(page.getByText('Your browser is set to Asia/Tokyo.')).toBeVisible();
    await page.getByRole('button', { name: 'Save time zone' }).click();
    await expect(page.getByText('Time zone saved ✓')).toBeVisible();

    await page.reload();
    await formReady(page.getByRole('combobox', { name: 'Time zone' }));
    await expect(page.getByRole('combobox', { name: 'Time zone' })).toHaveValue('Asia/Qyzylorda');

    await page.getByRole('button', { name: 'Use Asia/Tokyo' }).click();
    await expect(page.getByRole('combobox', { name: 'Time zone' })).toHaveValue('Asia/Tokyo');
  });
});

test('delete the account after confirming the password', async ({ page }) => {
  const username = await register(page);
  await page.getByRole('link', { name: 'Settings' }).click();
  const panel = page.getByRole('region', { name: 'Delete account' });
  const password = await formReady(panel.getByLabel('Password', { exact: true }));
  const remove = panel.getByRole('button', { name: 'Delete my account' });

  await password.fill(PASSWORD);
  await remove.click();
  await expect(panel.getByRole('alert')).toContainText('Tick the box');

  await panel.getByLabel('I understand that my data will be deleted for good').check();
  await password.fill('not-my-password');
  await remove.click();
  await expect(panel.getByRole('alert')).toHaveText('Your password is not correct.');

  await password.fill(PASSWORD);
  await remove.click();
  await expect(page).toHaveURL(/\/login/);

  // The account is gone: logging in with it fails.
  await (await formReady(page.getByLabel('Username'))).fill(username);
  await page.getByLabel('Password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.locator('p.error')).toBeVisible();
  await expect(page).toHaveURL(/\/login/);
});
