import { join } from 'node:path';

import { Page, expect, test } from '@playwright/test';

const OUT = join(__dirname, '..', '..', 'docs', 'screenshots');

async function save(page: Page, name: string): Promise<void> {
  // No hover effects, and fonts loaded, before capturing.
  await page.mouse.move(0, 0);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(OUT, `${name}.png`), fullPage: true, animations: 'disabled' });
}

test('capture the landing, decks, review and dashboard pages', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Features' })).toBeVisible();
  await save(page, 'landing');

  // The account created by `manage.py seed_demo`.
  await page.goto('/login');
  const username = page.getByLabel('Username');
  await expect(username).toHaveClass(/\bng-untouched\b/);
  await username.fill('demo');
  await page.getByLabel('Password').fill('exam-prep-demo');
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Your decks' })).toBeVisible();
  await expect(page.getByRole('link', { name: /Networking basics/ })).toBeVisible();
  await save(page, 'decks');

  await page.getByRole('link', { name: /Networking basics/ }).click();
  await page.getByRole('link', { name: 'Review due cards' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Review' })).toBeVisible();
  await page.getByRole('button', { name: /Show answer/ }).click();
  await save(page, 'review');

  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Dashboard' })).toBeVisible();
  await expect(page.getByText('Loading')).toHaveCount(0);
  await save(page, 'dashboard');
});
