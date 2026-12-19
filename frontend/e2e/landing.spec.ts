import { expect, test } from '@playwright/test';

import { register } from './helpers';

test('guests see the landing page with links to register and log in', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveTitle('exam-prep · Flashcards from your lecture notes');
  await expect(
    page.getByRole('heading', { level: 1, name: 'Turn lecture notes into flashcards' }),
  ).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Features' })).toBeVisible();

  await page.getByRole('link', { name: 'Create a free account' }).click();
  await expect(page).toHaveURL(/\/register$/);
  await page.goBack();
  await page.getByRole('main').getByRole('link', { name: 'Log in' }).first().click();
  await expect(page).toHaveURL(/\/login$/);
});

test('the decks live at /decks and logged-in users skip the landing page', async ({ page }) => {
  await register(page);
  await expect(page).toHaveURL(/\/decks$/);

  await page.goto('/');
  await expect(page).toHaveURL(/\/decks$/);
  await expect(page.getByRole('heading', { name: 'Your decks' })).toBeVisible();
});

test('the decks page asks guests to log in first', async ({ page }) => {
  await page.goto('/decks');
  await expect(page).toHaveURL(/\/login\?returnUrl=%2Fdecks$/);
});
